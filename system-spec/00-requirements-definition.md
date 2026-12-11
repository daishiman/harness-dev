---
status: confirmed
category: requirements-definition
---

# 要件定義書 (上位概念)

> 本章は spec-state.json の requirements_foundation を正本とする、システム構築の憲法。
> 以降の各技術章は frontmatter の serves_goals でここ (ゴール) へトレース (anchor) する。
> 上位概念がブレなければ、仕様が整った後もブレない。

- 確定マーカー: `status: confirmed`

## U1 本質的目的 (essential_purpose)

同じ repo のプラグインを、チーム向けの「プラグインの経路」と外部の利用者向けの「MCP の経路」の 2 つで、Claude Code と Codex のどちらからでも使えるようにし、作成から公開までを一続きにする。MCP の経路は、ログインした指定の利用者だけに提供し、契約が切れたら止められるようにする。

Claude Code と Codex のどちらからでも同じプラグインの機能を使えるようにし、プラグインの作成から公開までを一続きにして、MCP の利用と Worker からのプラグイン配布を、指定した利用者だけに提供する。

## U2 背景 (background)

(1) プラグインを端末やツールごとに個別に導入していて、手間と環境ごとの差が出ている。(2) チームメンバーと、契約した外部の利用者にもプラグインの機能を使ってもらう予定がある。外部の利用者は、契約が切れたら使えないようにしたい。(3) プラグインが 23 個に増え、1 つずつ手で整えるのが追いつかない。

(1) プラグインを端末やツールごとに個別に導入していて、手間と環境ごとの差が出ている。(2) 自分以外の人にもプラグインを使ってもらう予定がある。(3) プラグインが 23 個に増え、1 つずつ手で整えるのが追いつかない。

## U3 ゴール (goals)

| ID | ゴール |
|---|---|
| G1 | 同じ repo の各プラグインを、プラグインの経路（GitHub の marketplace から導入）と MCP の経路（Cloudflare にデプロイ）の 2 つで、Claude Code と Codex の両方から使える |
| G2 | MCP の経路は、権限を与えた人だけがログインして使え、権限を取り消すと次の呼び出しから使えない |
| G3 | プラグインと MCP を管理する UI/UX をデプロイし、そこで権限の付与と公開を運用できる |
| G4 | Harness Creator を改善し、プラグインを作ると、同じ中身からプラグインの経路と MCP の経路を自動で構築する (量産できる)。既定は両方で、片方だけにするかは作る人にヒアリングで確かめる。MCP の経路で動かないもの（hook・手元のファイルや git を扱う script）は自動で外し、一覧にする |

## U4 目標 (objectives)

| ID | 目標 | 測定基準 | 資するゴール |
|---|---|---|---|
| O1 | MCP をデプロイ済みで導入できるプラグインを増やす (harness-creator から始める) | MCP をデプロイ済みで導入できるプラグイン数 / plugins/ 直下のプラグイン数 (観測時点 23) | G1, G2, G3, G4 |
| O2 | 権限の無い人と、権限を取り消した人による MCP の利用を成功させない | 拒否テストで、権限の無い人と取り消した人の MCP の接続・呼び出しが成功した件数 (0 件であること) | G1, G2, G3, G4 |
| O3 | 新しいプラグインを作ってから MCP が使えるまでの手作業を減らす | プラグイン作成から MCP 利用開始までの手作業の手順数 | G1, G2, G3, G4 |
| O4 | 利用者の追加・削除、権限の付与・取消、プラグインの公開・非公開の6操作を、管理 UI だけで終えられるようにする | 管理 UI だけで終えられる操作の数 ÷ 6 | G3 |

## U5 成功基準 (success_criteria)

- **S1**: 権限のある人は、Claude Code と Codex の両方で MCP を導入し、ツールを呼び出せる
- **S2**: 権限の無い人と取り消した人は、MCP への接続と呼び出しを拒否される
- **S3**: 管理 UI で利用者を追加・削除でき、削除した人はその後 MCP を使えない
- **S4**: チームメンバーは、Claude Code と Codex の両方で、プラグインの経路からプラグインを導入・更新して使える
- **S5**: Harness Creator でプラグインを作ると、ヒアリングで選んだ経路（既定は両方）が構築され、選ばなかった経路は作られない

## U6 ステークホルダー (stakeholders)

- **SH1** (運用者): 依頼者本人。権限を与え、管理 UI を使ってプラグインと MCP を公開・管理する
- **SH2** (外部の利用者（指定利用者）): 契約の間、運用者から権限を与えられ、Claude Code / Codex / モバイルアプリから MCP の経路で使う人。契約が切れたら権限を取り消される
- **SH3** (指定外の人): 権限を持たない人（契約が切れた外部の利用者を含む）。MCP の利用を拒否される側
- **SH4** (チームメンバー): プラグインの経路でプラグインを導入し、更新しながら使う人。権限の確認は受けない

## U7 スコープ (scope)

- **対象 (in)**: Harness Creator の改善（プラグインの経路と MCP の経路の自動構築。既定は両方で、作る経路をヒアリングで確かめる）, plugins/ 配下の各プラグインの MCP 化と Cloudflare へのデプロイ, MCP の経路の権限管理 (ログインと、呼び出しごとの権限の確認で、権限のある人だけに絞る仕組み), プラグインの経路の整備 (GitHub の public な repo を marketplace にして、チームメンバーが導入・更新できるようにする), プラグインと MCP を管理する UI/UX の構築とデプロイ, プラグインの script を TypeScript へ書き換える (機能は変えない。パリティ試験で確かめる), 進め方: 仕組みの検討 -> harness-creator で構築 -> 他のプラグインへ展開
- **対象外 (out)**: 各プラグインの機能そのものの変更, 不特定多数への公開・販売, 有料プランを前提にした構成, public な repo からプラグインを直接導入する経路を制限すること, Worker からのプラグイン配布 (プラグインの経路は GitHub の marketplace で配る), プラグインの経路の利用を止めること (導入した人は、権限に関係なく使い続けられる), MCP の経路で、hook と、手元のファイル・git を扱う script を提供すること, MCP の経路で受け取り、手元に保存された内容の利用を止めること

## U8 制約 (constraints)

- **C1**: デプロイ先は Cloudflare (Cloudflare に接続してデプロイする)
- **C2**: Cloudflare は無料プランの範囲で使う
- **C3**: Claude Code と Codex の両方に対応する
- **C4**: プラグインの script は TypeScript で書く (手元は Node 22.18 以上で .ts を直接実行する)
- **C5**: Worker は推論 (LLM の呼び出し) をしない。推論は利用者の Claude Code／Codex の契約で行う

## U9 具体的にやりたいこと (concrete_intents)

| ID | やりたいこと | 資するゴール |
|---|---|---|
| I1 | プラグイン単位で MCP を構築し、デプロイする (§1) | G1 |
| I2 | Cloudflare に接続してデプロイする (§2) | G1 |
| I3 | Codex と Claude Code の両方に対応させる (§3) | G1 |
| I4 | まず Harness Creator を改善し、それを元に他のプラグインへ展開する (§4) | G4 |
| I5 | ディレクトリごとに MCP としてインストールできる形にする (§5) | G1, G4 |
| I6 | 指定ユーザーだけがプラグインと MCP を使える・インストールできる仕組みにする (§5・§8) | G2 |
| I7 | MCP とプラグインを管理する UI/UX を構築してデプロイする (§7・§9) | G3 |

## 確定の接地根拠 (承認)

> 上の `status` を確定たらしめている利用者承認の実体。承認範囲がここに現れない項目は、本章の確定内容ではない。

### 承認: `appr-005`

2026-11-25T12:36:30Z Round N4 の AskUserQuestion で、利用者が問「Harness Creator の改訂案を承認しますか？」に「a) 承認する」と回答した。問の前の本文で、U3 の G4・U5 の S5 (追加)・U7 の範囲 (含む) の1つめについて、N3 で承認した現行の文面と改訂案を並べた表を示し、「プラグインを構築しない」をプラグインの経路 (marketplace への登録) を作らないことと解釈していること、skill などの中身はどちらを選んでも repo に作ることを示した。改訂の内容は、利用者の自発的な補足 (qa-rn3-build-target-choice、2026-11-25T12:29:45Z) を G4・S5・範囲へ移したもの。選択肢は承認する・直してから承認する・保留の順に並べ、各選択肢の説明に利点と不利な点を併記した。推奨の印・既定選択なし。この承認の問では AI の推奨を示していない。U3・U5・U7 以外は前回の承認 (appr-004 と appr-001) の値のまま。

#### この承認で確定した U3 の根拠質疑: `qa-rn4-foundation-u3`

**問**

（Round N4 分離索引 U3 goals）Round N4 の問「Harness Creator の改訂」(qa-rn4-foundation-revision) のうち U3 の部分: G4 を 「Harness Creator を改善し、プラグインを作ると、同じ中身から MCP の経路も自動で構築される (量産できる)。MCP の経路で動かないもの（hook・手元のファイルや git を扱う script）は自動で外し、一覧にする」 から 「Harness Creator を改善し、プラグインを作ると、同じ中身からプラグインの経路と MCP の経路を自動で構築する (量産できる)。既定は両方で、片方だけにするかは作る人にヒアリングで確かめる。MCP の経路で動かないもの（hook・手元のファイルや git を扱う script）は自動で外し、一覧にする」 へ改訂する案を承認するか (G1〜G3 は変えない)

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round N4 の1回の AskUserQuestion で U3・U5・U7 の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち U3 の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。改訂の中身は qa-rn3-build-target-choice の利用者の補足から導いた。 / 回答時刻: 2026-11-25T12:36:30Z)

#### この承認で確定した U5 の根拠質疑: `qa-rn4-foundation-u5`

**問**

（Round N4 分離索引 U5 success_criteria）Round N4 の問「Harness Creator の改訂」(qa-rn4-foundation-revision) のうち U5 の部分: S5 「Harness Creator でプラグインを作ると、ヒアリングで選んだ経路（既定は両方）が構築され、選ばなかった経路は作られない」 を加える案を承認するか (S1〜S4 は変えない)

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round N4 の1回の AskUserQuestion で U3・U5・U7 の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち U5 の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。改訂の中身は qa-rn3-build-target-choice の利用者の補足から導いた。 / 回答時刻: 2026-11-25T12:36:30Z)

#### この承認で確定した U7 の根拠質疑: `qa-rn4-foundation-u7`

**問**

（Round N4 分離索引 U7 scope）Round N4 の問「Harness Creator の改訂」(qa-rn4-foundation-revision) のうち U7 の部分: scope.in の1つめを 「Harness Creator の改善 (プラグインと合わせた MCP の自動構築)」 から 「Harness Creator の改善（プラグインの経路と MCP の経路の自動構築。既定は両方で、作る経路をヒアリングで確かめる）」 へ改訂する案を承認するか (他の項目は変えない)

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round N4 の1回の AskUserQuestion で U3・U5・U7 の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち U7 の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。改訂の中身は qa-rn3-build-target-choice の利用者の補足から導いた。 / 回答時刻: 2026-11-25T12:36:30Z)

#### この承認を名指ししている質疑: `qa-ro-domain-model`

**問**

（Round O データの構成）O1: データの構成を、本文の改訂案（E11 配布 token を削除、E8 から archive の sha256 を外し MCP の経路を作ったプラグインだけを載せる、E12 は管理者が消せる）で確定しますか？
選択肢 (提示順): a) この案で確定する — 次の設計へ進める。そのかわり、後で変えるときは reopen して問い直す手順が要る / b) 一部を直してから確定 — 直す点を反映した案を、もう一度示してから確定する。そのかわり、確定は次の回になる。直す点は Other に書く / 保留 — いまは決めず、あとで決める。backend 章などは古い構成（E11 あり）のまま未確定として残る / 自由記述 (Other)

**答**

a) この案で確定する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。domain-model の論点で、qa-rg2-domain-model (Round G2) の E1〜E14 を、Round N〜N4 の決定 (プラグインの経路は GitHub の public な marketplace で配り Worker から配らない、MCP の経路は Worker の中で完結する機能に限る、appr-004/appr-005) に合わせて改訂する案を確定する問。本文に、対象ごとにいまの確定内容と改訂案を並べた表を示した。改訂案の全文: 【D1・Better Auth が生成する表 (変えない)】E1 user / E2 account / E3 session (既定 7 日、cookieCache を使わない) / E4 verification / E5 twoFactor (全員の TOTP)。【D1・アプリの表】E6 利用者プロフィール (変えない) / E7 許可リスト (変えない) / E8 プラグイン (名前・版・公開の状態・deleted_at。archive の sha256 を外し、MCP の経路を作ったプラグインだけを載せる) / E9 capability (tool/prompt/resource の別。MCP の経路から外したもの (hook・手元のファイルを扱う script) は載せず、外したものの一覧は Harness Creator が出す) / E10 権限 (変えない) / E11 配布 token (削除。Worker から配らないため) / E12 監査ログ (90 日で消す・管理者が消せる。Round L の回答に合わせる)。【KV・workers-oauth-provider】E13 OAuth client / E14 OAuth grant と token (変えない)。【関係】E1 と E11 の 1 対多を外す。ほかは変えない。【呼び出しのたびの 3 点の確認】E6 が有効・E10 に権限がある・E8 が公開中 (変えない)。 AI の推奨 (参考: a、信頼度 高。変更は廃止に伴う削除と決定済みの内容に合わせる修正だけ) を示した。利用者は a (この案で確定する) を選んだ (AI の推奨と同じ選択)。qa-rg2-domain-model を置き換える。 / 回答時刻: 2026-11-25T13:00:50Z)

### 承認: `appr-004`

2026-11-25T12:28:49Z Round N3 の AskUserQuestion で、利用者が問「上の表の改訂案（U1〜U8 の変更。U9 は変えない）を承認しますか？」に「a) 承認する」と回答した。問の前の本文で、U ごとに現行と改訂案の文面を並べた表を示し、U9 は書面の依頼の要約なので文面を変えず I6 の範囲は U7 で示すことと、承認すると Worker からのプラグイン配布が範囲外になり配布 token (E11) と Worker 上の archive の設計がなくなることを示した。改訂の内容は、Round N・N2 の回答 (qa-rn-local-scope・qa-rn-body-location・qa-rn-script-runtime・qa-rn-inference・qa-rn-channel-separation・qa-rn2-local-file-script) を、同じ repo から作るプラグインの経路 (チーム向け・止めない) と MCP の経路 (外部の利用者向け・ログインした人だけ・契約が切れたら止める) の2つの経路として上位概念へ移したもの。選択肢は承認する・直してから承認する・保留の順に並べ、各選択肢の説明に利点と不利な点を併記した。推奨の印・既定選択なし。この承認の問では AI の推奨を示していない。

#### この承認で確定した U1 の根拠質疑: `qa-rn3-foundation-u1`

**問**

（Round N3 分離索引 U1 essential_purpose）Round N3 の問「上位概念の改訂」(qa-rn3-foundation-revision) のうち U1 の部分: essential_purpose を 「Claude Code と Codex のどちらからでも同じプラグインの機能を使えるようにし、プラグインの作成から公開までを一続きにして、MCP の利用と Worker からのプラグイン配布を、指定した利用者だけに提供する。」 から 「同じ repo のプラグインを、チーム向けの「プラグインの経路」と外部の利用者向けの「MCP の経路」の 2 つで、Claude Code と Codex のどちらからでも使えるようにし、作成から公開までを一続きにする。MCP の経路は、ログインした指定の利用者だけに提供し、契約が切れたら止められるようにする。」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round N3 の 1 回の AskUserQuestion で U1〜U8 の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち U1 の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。改訂の中身は qa-rn-local-scope・qa-rn-channel-separation の回答から導いた。 / 回答時刻: 2026-11-25T12:28:49Z)

#### この承認で確定した U2 の根拠質疑: `qa-rn3-foundation-u2`

**問**

（Round N3 分離索引 U2 background）Round N3 の問「上位概念の改訂」(qa-rn3-foundation-revision) のうち U2 の部分: background の (2) を 「自分以外の人にもプラグインを使ってもらう予定がある」 から 「チームメンバーと、契約した外部の利用者にもプラグインの機能を使ってもらう予定がある。外部の利用者は、契約が切れたら使えないようにしたい」 へ改訂する案を承認するか ((1)・(3) は変えない)

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round N3 の 1 回の AskUserQuestion で U1〜U8 の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち U2 の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。改訂の中身は qa-rn-local-scope の回答から導いた。 / 回答時刻: 2026-11-25T12:28:49Z)

#### この承認で確定した U4 の根拠質疑: `qa-rn3-foundation-u4`

**問**

（Round N3 分離索引 U4 objectives）Round N3 の問「上位概念の改訂」(qa-rn3-foundation-revision) のうち U4 の部分: O2 の text を 「権限の無い人による MCP 接続と Worker 経由のプラグイン導入を成功させない」 から 「権限の無い人と、権限を取り消した人による MCP の利用を成功させない」 へ、measure を 「拒否テストで、権限の無い人の MCP 接続と Worker 経由のプラグイン導入が成功した件数 (0 件であること)」 から 「拒否テストで、権限の無い人と取り消した人の MCP の接続・呼び出しが成功した件数 (0 件であること)」 へ改訂する案を承認するか (O1・O3・O4 と各 serves は変えない)

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round N3 の 1 回の AskUserQuestion で U1〜U8 の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち U4 の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。改訂の中身は qa-rn-channel-separation の回答から導いた。 / 回答時刻: 2026-11-25T12:28:49Z)

#### この承認で確定した U6 の根拠質疑: `qa-rn3-foundation-u6`

**問**

（Round N3 分離索引 U6 stakeholders）Round N3 の問「上位概念の改訂」(qa-rn3-foundation-revision) のうち U6 の部分: SH2 を 「指定利用者: 運用者から権限を与えられ、Claude Code / Codex / モバイルアプリからプラグインと MCP を使う人」 から 「外部の利用者（指定利用者）: 契約の間、運用者から権限を与えられ、Claude Code / Codex / モバイルアプリから MCP の経路で使う人。契約が切れたら権限を取り消される」 へ、SH3 を 「権限を持たず、MCP の利用と Worker 経由のプラグイン導入を拒否される側」 から 「権限を持たない人（契約が切れた外部の利用者を含む）。MCP の利用を拒否される側」 へ改訂し、SH4 「チームメンバー: プラグインの経路でプラグインを導入し、更新しながら使う人。権限の確認は受けない」 を加える案を承認するか (SH1 は変えない)

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round N3 の 1 回の AskUserQuestion で U1〜U8 の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち U6 の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。改訂の中身は qa-rn-local-scope・qa-rn-channel-separation の回答から導いた。 / 回答時刻: 2026-11-25T12:28:49Z)

#### この承認で確定した U8 の根拠質疑: `qa-rn3-foundation-u8`

**問**

（Round N3 分離索引 U8 constraints）Round N3 の問「上位概念の改訂」(qa-rn3-foundation-revision) のうち U8 の部分: 制約 C5 「Worker は推論 (LLM の呼び出し) をしない。推論は利用者の Claude Code／Codex の契約で行う」 を加える案を承認するか (C1〜C4 は変えない)

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round N3 の 1 回の AskUserQuestion で U1〜U8 の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち U8 の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。改訂の中身は qa-rn-inference の回答から導いた。 / 回答時刻: 2026-11-25T12:28:49Z)

#### この承認を名指ししている質疑: `qa-ro-domain-model`

**問**

（Round O データの構成）O1: データの構成を、本文の改訂案（E11 配布 token を削除、E8 から archive の sha256 を外し MCP の経路を作ったプラグインだけを載せる、E12 は管理者が消せる）で確定しますか？
選択肢 (提示順): a) この案で確定する — 次の設計へ進める。そのかわり、後で変えるときは reopen して問い直す手順が要る / b) 一部を直してから確定 — 直す点を反映した案を、もう一度示してから確定する。そのかわり、確定は次の回になる。直す点は Other に書く / 保留 — いまは決めず、あとで決める。backend 章などは古い構成（E11 あり）のまま未確定として残る / 自由記述 (Other)

**答**

a) この案で確定する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。domain-model の論点で、qa-rg2-domain-model (Round G2) の E1〜E14 を、Round N〜N4 の決定 (プラグインの経路は GitHub の public な marketplace で配り Worker から配らない、MCP の経路は Worker の中で完結する機能に限る、appr-004/appr-005) に合わせて改訂する案を確定する問。本文に、対象ごとにいまの確定内容と改訂案を並べた表を示した。改訂案の全文: 【D1・Better Auth が生成する表 (変えない)】E1 user / E2 account / E3 session (既定 7 日、cookieCache を使わない) / E4 verification / E5 twoFactor (全員の TOTP)。【D1・アプリの表】E6 利用者プロフィール (変えない) / E7 許可リスト (変えない) / E8 プラグイン (名前・版・公開の状態・deleted_at。archive の sha256 を外し、MCP の経路を作ったプラグインだけを載せる) / E9 capability (tool/prompt/resource の別。MCP の経路から外したもの (hook・手元のファイルを扱う script) は載せず、外したものの一覧は Harness Creator が出す) / E10 権限 (変えない) / E11 配布 token (削除。Worker から配らないため) / E12 監査ログ (90 日で消す・管理者が消せる。Round L の回答に合わせる)。【KV・workers-oauth-provider】E13 OAuth client / E14 OAuth grant と token (変えない)。【関係】E1 と E11 の 1 対多を外す。ほかは変えない。【呼び出しのたびの 3 点の確認】E6 が有効・E10 に権限がある・E8 が公開中 (変えない)。 AI の推奨 (参考: a、信頼度 高。変更は廃止に伴う削除と決定済みの内容に合わせる修正だけ) を示した。利用者は a (この案で確定する) を選んだ (AI の推奨と同じ選択)。qa-rg2-domain-model を置き換える。 / 回答時刻: 2026-11-25T13:00:50Z)

### 承認: `appr-001`

2026-11-24T12:52:17Z 利用者が「ok」と返答し、U1-U9 と対象環境の要約 (表) を承認した。提示した問 (逐語): 「この内容で上位概念を確定してよいですか？ 次の3つのどれかでご返答ください。」 選択肢 (提示順): 1) 確定: この内容で確定し、カテゴリ別の技術ヒアリングに進みます。 2) 修正: 直したい U と内容を書いてください。直したあと、もう一度確認します。 3) 保留: spec をここで止めます。後続の verb も実行しません。 推奨の印は付けていない。要約表では AI が補った項目 (U4 O3・U5 S3・U7 対象外) に※を付けて確認を依頼した。回答「ok」を選択肢 1) 確定として扱う。

#### この承認で確定した U9 の根拠質疑: `qa-foundation-u9`

**問**

書面入力 system-spec/sources/feature-request.md §1 の U9 (具体的にやりたいこと) は何か

**答**

このプラグ単位でMCPを構築したいと思ってます。MCPを構築するためにデプロイしてほしいなと思ってます。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 利用者の書面入力 system-spec/sources/feature-request.md §1 を逐語で索引化 (AI 生成文を含まない)。具体的にやりたいことは §1-§9 の各段落から列挙し、本索引は起点の §1 を指す。 U1-U9 の値は要約の利用者承認で確定する / 回答時刻: 2026-11-24T12:34:01Z)

#### この承認を名指ししている質疑: `qa-rd-foundation-u3`

**問**

（Round D 分離索引 U3 goals）Round D の問「改訂の承認」(qa-rd-foundation-revision) のうち U3 の部分: G2 を 「プラグインと MCP の両方を、権限を与えた人だけが導入・利用できる」 から 「MCP の利用と Worker 経由のプラグイン導入を、権限を与えた人だけができる」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。G1・G3・G4 は qa-foundation-u3 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)

#### この承認を名指ししている質疑: `qa-rd-foundation-u4`

**問**

（Round D 分離索引 U4 objectives）Round D の問「改訂の承認」(qa-rd-foundation-revision) のうち U4 の部分: O2 の text を 「権限の無い人による MCP 接続とプラグイン導入を成功させない」 から 「権限の無い人による MCP 接続と Worker 経由のプラグイン導入を成功させない」 へ、measure を 「拒否テストで権限の無い人の MCP 接続・プラグイン導入が成功した件数 (0 件であること)」 から 「拒否テストで、権限の無い人の MCP 接続と Worker 経由のプラグイン導入が成功した件数 (0 件であること)」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。O1・O3 は qa-foundation-u4 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)

#### この承認を名指ししている質疑: `qa-rd-foundation-u5`

**問**

（Round D 分離索引 U5 success_criteria）Round D の問「改訂の承認」(qa-rd-foundation-revision) のうち U5 の部分: S2 を 「権限の無い人は、プラグインの導入も MCP への接続も拒否される」 から 「権限の無い人は、MCP への接続も Worker 経由のプラグイン導入も拒否される」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。S1・S3 は qa-foundation-u5 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)

#### この承認を名指ししている質疑: `qa-rd-foundation-u6`

**問**

（Round D 分離索引 U6 stakeholders）Round D の問「改訂の承認」(qa-rd-foundation-revision) のうち U6 の部分: SH3 を 「権限を持たず、プラグインの導入と MCP の利用を拒否される側」 から 「権限を持たず、MCP の利用と Worker 経由のプラグイン導入を拒否される側」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。SH1・SH2 は qa-foundation-u6 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)

#### この承認を名指ししている質疑: `qa-rd-foundation-u8`

**問**

（Round D 分離索引 U8 constraints）Round D の問「TS書き換え」(qa-rd-ts-scope) のうち U8 の部分: 制約 C4 「プラグインの script は TypeScript で書く (手元は Node 22.18 以上で .ts を直接実行する)」 を加えるか

**答**

a) 要件に入れる

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。C1-C3 は qa-foundation-u8 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)

#### この承認を名指ししている質疑: `qa-rd-foundation-u7`

**問**

（Round D 分離索引 U7 scope）Round D の問「改訂の承認」(qa-rd-foundation-revision) と Round D の問「TS書き換え」(qa-rd-ts-scope) のうち U7 の部分: scope.in の 3 つめを 「プラグインと MCP の権限管理 (権限のある人だけが導入・利用できる仕組み)」 から 「プラグインと MCP の権限管理 (MCP の利用と Worker 経由のプラグイン配布を、権限のある人だけに絞る仕組み)」 へ改訂し、scope.out に 「public な repo からプラグインを直接導入する経路を制限すること」 を加える案 (前者の問) と、scope.in に 「プラグインの script を TypeScript へ書き換える (機能は変えない。パリティ試験で確かめる)」 を加える案 (後者の問) を承認するか

**答**

問「改訂の承認」への回答: a) 承認する。問「TS書き換え」への回答: a) 要件に入れる。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。U7 は 2 つの問の両方で改訂されるため、2 つの回答の逐語を問の名前を添えて並べた。scope.in の他の項目と scope.out の既存 3 項目は qa-foundation-u7 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)

#### この承認を名指ししている質疑: `qa-rm-foundation-approval`

**問**

（Round M 要件の承認）U4 の改訂（O1〜O3 を G1〜G4 に紐づけ、G3 に紐づく O4 を足す）を含む、上の U1〜U9 の要約を承認しますか？
選択肢 (提示順): 承認する — この内容で確定し、仕様書を作り直す。後で変えるときは、もう一度問い直して承認を取る / 直してから承認する — 直す点を Other に書く。反映した案をもう一度示してから承認するので、確定は次の回になる / 保留 — いまは決めず、あとで検討する / 自由記述 (Other)

**答**

承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の3回目/全3回)。2026-11-25T08:38:04Z Round M の AskUserQuestion で、利用者が問「U4 の改訂（O1〜O3 を G1〜G4 に紐づけ、G3 に紐づく O4 を足す）を含む、上の U1〜U9 の要約を承認しますか？」に「承認する」と回答した。問の前の本文で、U4 の目標 O1〜O4 について、文面・測り方 (変更なし) と、いまの紐づけ・改訂後の紐づけを並べた表を示し、続けて改訂後の U1〜U9 の要約の表を示した。U4 以外は前回の承認 (appr-002 と appr-001) の値のままであることを本文で示した。改訂の内容は、O1・O2・O3 の serves を [G1, G2, G3, G4] にすることと、O4「利用者の追加・削除、権限の付与・取消、プラグインの公開・非公開の6操作を、管理 UI だけで終えられるようにする」(測り方「管理 UI だけで終えられる操作の数 ÷ 6」、serves [G3]) を加えること。どちらも 2026-11-25T08:06:33Z の問 (qa-rm-o1-serves〜qa-rm-g3-objective) への回答をそのまま反映した。選択肢は承認する・直してから承認する・保留の順に並べた。推奨の印・既定選択なし。この承認の問では AI の推奨を示していない。 / 回答時刻: 2026-11-25T08:38:04Z)

- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)

### 承認: `appr-003`

2026-11-25T08:38:04Z Round M の AskUserQuestion で、利用者が問「U4 の改訂（O1〜O3 を G1〜G4 に紐づけ、G3 に紐づく O4 を足す）を含む、上の U1〜U9 の要約を承認しますか？」に「承認する」と回答した。問の前の本文で、U4 の目標 O1〜O4 について、文面・測り方 (変更なし) と、いまの紐づけ・改訂後の紐づけを並べた表を示し、続けて改訂後の U1〜U9 の要約の表を示した。U4 以外は前回の承認 (appr-002 と appr-001) の値のままであることを本文で示した。改訂の内容は、O1・O2・O3 の serves を [G1, G2, G3, G4] にすることと、O4「利用者の追加・削除、権限の付与・取消、プラグインの公開・非公開の6操作を、管理 UI だけで終えられるようにする」(測り方「管理 UI だけで終えられる操作の数 ÷ 6」、serves [G3]) を加えること。どちらも 2026-11-25T08:06:33Z の問 (qa-rm-o1-serves〜qa-rm-g3-objective) への回答をそのまま反映した。選択肢は承認する・直してから承認する・保留の順に並べた。推奨の印・既定選択なし。この承認の問では AI の推奨を示していない。

#### この承認で確定した U4 の根拠質疑: `qa-rm-foundation-u4`

**問**

（Round M 分離索引 U4 objectives）Round M の承認の問 (qa-rm-foundation-approval) のうち U4 の部分: O1・O2・O3 の serves を [G1, G2, G3, G4] とし、O4「利用者の追加・削除、権限の付与・取消、プラグインの公開・非公開の6操作を、管理 UI だけで終えられるようにする」(measure「管理 UI だけで終えられる操作の数 ÷ 6」、serves [G3]) を加える改訂を承認するか

**答**

承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round M の 1 回の AskUserQuestion で、改訂を含む要件の要約をまとめて承認したため、当該の項目の根拠を effective_source_refs に結べるよう、元の問のうち当該の項目の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。O1〜O3 の text と measure は qa-rd-foundation-u4 (appr-002) の値のまま変えていない。紐づけと O4 の追加の各論点は、qa-rm-o1-serves・qa-rm-o2-serves・qa-rm-o3-serves・qa-rm-g3-objective で回答を得た。 / 回答時刻: 2026-11-25T08:38:04Z)

### 承認: `appr-002`

2026-11-24T15:00:32Z Round D の AskUserQuestion で、利用者が問「改訂の承認」に「a) 承認する」、問「TS書き換え」に「a) 要件に入れる」と回答した。これにより、問の前の表で現行と改訂後の逐語を並べて示した requirements_foundation の改訂 (essential_purpose の末尾・G2・O2 の text と measure・S2・SH3・scope.in の 3 つめと TypeScript への書き換えの追加・scope.out への追加・制約 C4 の追加) を承認した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨は比較の後の別の段で参考として示した。

#### この承認で確定した U1 の根拠質疑: `qa-rd-foundation-u1`

**問**

（Round D 分離索引 U1 essential_purpose）Round D の問「改訂の承認」(qa-rd-foundation-revision) のうち U1 の部分: essential_purpose の末尾を 「プラグインと MCP の両方を指定した利用者だけに提供する。」 から 「MCP の利用と Worker からのプラグイン配布を、指定した利用者だけに提供する。」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。前半の文は改訂していない。 / 回答時刻: 2026-11-24T15:00:32Z)

#### この承認で確定した U3 の根拠質疑: `qa-rd-foundation-u3`

**問**

（Round D 分離索引 U3 goals）Round D の問「改訂の承認」(qa-rd-foundation-revision) のうち U3 の部分: G2 を 「プラグインと MCP の両方を、権限を与えた人だけが導入・利用できる」 から 「MCP の利用と Worker 経由のプラグイン導入を、権限を与えた人だけができる」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。G1・G3・G4 は qa-foundation-u3 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

#### この承認で確定した U5 の根拠質疑: `qa-rd-foundation-u5`

**問**

（Round D 分離索引 U5 success_criteria）Round D の問「改訂の承認」(qa-rd-foundation-revision) のうち U5 の部分: S2 を 「権限の無い人は、プラグインの導入も MCP への接続も拒否される」 から 「権限の無い人は、MCP への接続も Worker 経由のプラグイン導入も拒否される」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。S1・S3 は qa-foundation-u5 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

#### この承認で確定した U6 の根拠質疑: `qa-rd-foundation-u6`

**問**

（Round D 分離索引 U6 stakeholders）Round D の問「改訂の承認」(qa-rd-foundation-revision) のうち U6 の部分: SH3 を 「権限を持たず、プラグインの導入と MCP の利用を拒否される側」 から 「権限を持たず、MCP の利用と Worker 経由のプラグイン導入を拒否される側」 へ改訂する案を承認するか

**答**

a) 承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。SH1・SH2 は qa-foundation-u6 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

#### この承認で確定した U7 の根拠質疑: `qa-rd-foundation-u7`

**問**

（Round D 分離索引 U7 scope）Round D の問「改訂の承認」(qa-rd-foundation-revision) と Round D の問「TS書き換え」(qa-rd-ts-scope) のうち U7 の部分: scope.in の 3 つめを 「プラグインと MCP の権限管理 (権限のある人だけが導入・利用できる仕組み)」 から 「プラグインと MCP の権限管理 (MCP の利用と Worker 経由のプラグイン配布を、権限のある人だけに絞る仕組み)」 へ改訂し、scope.out に 「public な repo からプラグインを直接導入する経路を制限すること」 を加える案 (前者の問) と、scope.in に 「プラグインの script を TypeScript へ書き換える (機能は変えない。パリティ試験で確かめる)」 を加える案 (後者の問) を承認するか

**答**

問「改訂の承認」への回答: a) 承認する。問「TS書き換え」への回答: a) 要件に入れる。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。U7 は 2 つの問の両方で改訂されるため、2 つの回答の逐語を問の名前を添えて並べた。scope.in の他の項目と scope.out の既存 3 項目は qa-foundation-u7 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

#### この承認で確定した U8 の根拠質疑: `qa-rd-foundation-u8`

**問**

（Round D 分離索引 U8 constraints）Round D の問「TS書き換え」(qa-rd-ts-scope) のうち U8 の部分: 制約 C4 「プラグインの script は TypeScript で書く (手元は Node 22.18 以上で .ts を直接実行する)」 を加えるか

**答**

a) 要件に入れる

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round D の 1 回の AskUserQuestion で複数の U の改訂をまとめて承認したため、U ごとの根拠を effective_source_refs に結べるよう、元の問のうち当該 U の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。C1-C3 は qa-foundation-u8 (appr-001) で確定した値のまま変えていない。 / 回答時刻: 2026-11-24T15:00:32Z)

#### この承認を名指ししている質疑: `qa-rm-foundation-u4`

**問**

（Round M 分離索引 U4 objectives）Round M の承認の問 (qa-rm-foundation-approval) のうち U4 の部分: O1・O2・O3 の serves を [G1, G2, G3, G4] とし、O4「利用者の追加・削除、権限の付与・取消、プラグインの公開・非公開の6操作を、管理 UI だけで終えられるようにする」(measure「管理 UI だけで終えられる操作の数 ÷ 6」、serves [G3]) を加える改訂を承認するか

**答**

承認する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 分離索引: Round M の 1 回の AskUserQuestion で、改訂を含む要件の要約をまとめて承認したため、当該の項目の根拠を effective_source_refs に結べるよう、元の問のうち当該の項目の部分だけを1論点として切り出した。answer は元の問への利用者の回答の逐語。問と選択肢の全文は元の qa entry にある。O1〜O3 の text と measure は qa-rd-foundation-u4 (appr-002) の値のまま変えていない。紐づけと O4 の追加の各論点は、qa-rm-o1-serves・qa-rm-o2-serves・qa-rm-o3-serves・qa-rm-g3-objective で回答を得た。 / 回答時刻: 2026-11-25T08:38:04Z)

- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)

## 意思決定支援 (decisions)

| ID | 論点 | 状態 | 選択肢 (費用・適合・注意点) | AI推奨 | ユーザー決定 | 資するゴール | 判断に使った設計知識 |
|---|---|---|---|---|---|---|---|
| dec-mcp-auth | Cloudflare 上の MCP server へ、指定した利用者だけが接続できるようにする認証・認可の方式をどれにするか | confirmed | opt-a:Cloudflare Access の managed OAuth (MCP server portal) に認可を任せる / cost=free 0 USD/monthly (TCO: Zero Trust の Free プランは 50 users まで 0 USD。51 人以上は Pay-as-you-go の 1 user あたり月 7 USD へ移る) / free=Zero Trust Free は 50 users まで、Free のカスタム application は 50 まで。portal 1 つで最大 120 server を束ねられる / fit=G2: Emails / Groups の policy で指定利用者だけを通せる。G3: 権限は Zero Trust のダッシュボードで変える。自作の管理 UI から変えるには Cloudflare の API を呼ぶ必要がある。G1: 接続は portal 経由になる / pros=認可サーバーのコードを自分で持たなくてよい, Emails / Groups / Country / Device Posture の policy を Cloudflare がエッジで強制する, 1 つの portal で最大 120 server を束ねられる / cons=管理 UI から権限を変えるには Cloudflare API と API token の管理が要る, 51 人以上になると Pay-as-you-go の料金が掛かる, キットの better-auth-google-gate は、Access の識別情報をアプリ内の権限に使う折衷案を採らない規則なので、管理 UI 側の Better Auth と権限データが二重になる / risks=Claude の custom connector が求める 401 と Protected Resource Metadata の応答、CIMD か DCR による client 登録を Access の managed OAuth が満たすかは、今回の出典では確かめていない, portal を経由しない直接 URL が残ると policy を迂回される / lock-in=高い。権限の正本が Cloudflare Zero Trust の policy に置かれる / ops=低から中。IdP 連携と policy はダッシュボードで済むが、管理 UI との同期は別途作る / evidence=https://developers.cloudflare.com/cloudflare-one/access-controls/ai-controls/mcp-portals/, https://developers.cloudflare.com/cloudflare-one/account-limits/, https://www.cloudflare.com/plans/sase-zero-trust/, https://claude.com/docs/connectors/building/authentication<br>opt-b:workers-oauth-provider で Workers 上に OAuth 2.1 の認可サーバーを置き、許可リストを管理 UI と共有する / cost=free 0 USD/monthly (TCO: Workers Free・KV Free・D1 Free の範囲で 0 USD。KV Free の書き込み 1,000 回/日が token 発行回数の実質の上限になりうる) / free=Workers Free は 1 日 100,000 リクエスト・CPU 10 ms/リクエスト。KV Free は書き込み 1,000 回/日・読み取り 100,000 回/日。D1 Free は書き込み 10 万行/日 / fit=G2: 許可リストを自分のデータとして持つので、個人単位で許可と取消ができる。G3: 管理 UI と同じデータを見るので、UI の変更がそのまま反映される。G1: MCP 仕様の PRM・CIMD・audience 検証に沿って作れ、Claude Code と Codex の OAuth (CIMD / DCR) と合う。G4: Harness Creator の雛形に組み込みやすい / pros=権限の正本を管理 UI と同じ場所に 1 つだけ持てる, 無料枠の範囲で動く, Cloudflare の remote MCP 手引きが案内している公式 library で、tool 内では getMcpAuthContext() で利用者を得られる, v1.3.0 で CIMD の取得結果を保持する fallback が入った / cons=認可サーバーの設定と library の更新を自分で追う必要がある, ログイン画面のための上流 IdP (Google など) の登録が別に要る / risks=audience 検証の漏れなど、設定の誤りがそのまま穴になる, KV の書き込み上限に当たると、その日は token を発行できなくなる / lock-in=中。library は Workers 専用だが、OAuth 2.1 と MCP の認可仕様は標準 / ops=中。上流 IdP の設定、secret の管理、library の更新が要る / evidence=https://github.com/cloudflare/workers-oauth-provider/releases, https://developers.cloudflare.com/agents/guides/remote-mcp-server/, https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization, https://claude.com/docs/connectors/building/authentication, https://learn.chatgpt.com/docs/extend/mcp?surface=cli, https://developers.cloudflare.com/kv/platform/limits/, https://github.com/cloudflare/workers-oauth-provider, https://github.com/cloudflare/workers-oauth-provider/blob/main/docs/authorization-server.md<br>opt-c:管理 UI が利用者ごとの固定 token (Bearer) を発行し、各クライアントが header で送る / cost=free 0 USD/monthly (TCO: Workers Free と D1 Free の範囲で 0 USD) / free=Workers Free は 1 日 100,000 リクエスト。Claude の custom connector の static credential は beta で、Free の custom connector は 1 つまで / fit=G2: 発行した token を持つ人だけが使える。G3: 管理 UI で発行と失効ができる。G1: Claude Code は headersHelper、Codex は bearer_token_env_var で送れる。claude.ai とモバイルは beta の static credential に頼る / pros=構成が最も単純で、上流 IdP が要らない, Claude Code と Codex の両方に header で token を渡す設定がある / cons=token の配布・保管・入れ替えを利用者に任せることになる, OAuth のような同意画面と、期限付き token の自動更新が無い / risks=token の漏えい時に被害が出やすい, claude.ai とモバイルでの利用が beta 機能に依存し、OAuth 接続では Authorization header を設定できない / lock-in=低い / ops=低から中。token の発行・失効・入れ替えの運用が要る / evidence=https://code.claude.com/docs/en/mcp, https://learn.chatgpt.com/docs/extend/mcp?surface=cli, https://claude.com/docs/connectors/building/authentication, https://claude.com/docs/connectors/custom/remote-mcp, https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization | opt-b — G2 と G3 は「管理 UI で指定した人だけが使える」ことを求めている。opt-b なら権限の正本を管理 UI と同じデータに 1 つだけ置ける。MCP 仕様が MUST とする PRM と audience 検証に沿い、Claude Code・claude.ai・Codex が対応する OAuth (CIMD / DCR) で接続できる。費用は無料枠に収まる。opt-a は認可の実装を減らせるが、権限の正本が Zero Trust 側に移り、キットが管理 UI に使う Better Auth と二重になる。opt-c は最も単純だが、MCP 仕様の SHOULD から外れ、モバイルでの利用が beta 機能に依存する (注意: 上流 IdP として Google のログインを使う場合、Google Cloud Console での OAuth client 作成は利用者の手作業になる, KV Free の書き込み 1,000 回/日を超える利用が見込まれるなら、token の保存先や有料プランを見直す。[無料枠の設計条件 2026-11-25 確認] workers-oauth-provider は access token を KV の record (token:<user>:<grant>:<id>) に保存して KV の TTL で消し、refresh token は使うたびに入れ替える。既定の有効期限は access token が 1 時間 (accessTokenTTL)、refresh token が 30 日 (refreshTokenTTL)。access token を出し直すたびに KV へ書くので、利用者が多いと 1,000 回/日に近づく。取消は token の期限ではなく、呼び出しごとの D1 の3点の確認で効くため、accessTokenTTL を延ばしても取消の速さは変わらない。そこで accessTokenTTL を長めに取り、KV の書込みを抑える。値は実装で利用者数から決める [Round P2] 値は12時間 (43,200秒) を設計値とし、KV の書込みの実測で見直す。token の更新のときは tokenExchangeCallback で D1 の利用者の状態を確かめ、active でなければ invalid_grant で grant ごと取り消す [Round P3 で改めた] 値は7日 (604,800秒) を設計値とし、refreshTokenIdleTTL を30日 (更新のたびに延びる) にする。resource はプラグインごとの URL (https://<host>/<plugin>/mcp) で、grant と token はプラグインごとにでき、revokeExistingGrants はプラグイン同士で grant を消し合わない。KV の書込み/日 ≈ U×C×P×2÷7 + 新しい認可×3 + client の登録で、予算は700回 (無料枠の7割)。U=50・C=3・P=5 で約214回。12時間では P=5 で約3,000回になり、無料枠を超える。P が10を超える見込みなら、束ねた入口を利用者に問い直す [Round P4 で改めた] token の更新のときは、tokenExchangeCallback で、props に入れたプラグインについて E6 (利用者が active)・E10 (その利用者×プラグインの有効な権限)・E8 (公開中) を D1 の1クエリで確かめ、どれかが偽なら invalid_grant で grant ごと取り消す (P2 の「利用者の状態」だけの確認を広げた)。初めての接続の認可は U×C×P 件 (U=50・C=3・P=5 で750件、KV の書込み2,250回) になるので、新しい認可は1日あたり (700 − 更新の分) ÷ 3 ≈ 160件 (約10人分) までとし、導入を数日に分ける。上限に達した日の拒否は T8 の受け入れた残る危険とする, Claude の custom connector の要件 (401 応答、PRM の resource と URL の完全一致、PKCE S256、Anthropic の egress range からの到達) を実機で確かめる必要がある; confidence=medium; checked=2026-11-25T13:12:54Z) | opt-b @ 2026-11-25T08:32:26Z | G1, G2, G3 | `plugins/system-spec-harness/skills/ref-system-design-knowledge/references/ddd.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念` |
| dec-plugin-distribution | 権限を与えた人だけがプラグインをインストールできるようにする配布方式をどれにするか | confirmed | opt-a:GitHub の private repository を marketplace にし、閲覧権限を持つ人だけが取得できるようにする / cost=free 0 USD/monthly (TCO: GitHub Free は $0 で、public と private の repository を無制限に使える (2026-11-25T09:59:29Z〜09:59:48Z に確認)。Codex 側の取り込みには ChatGPT の workspace admin の権限が要る) / free=GitHub Free は public・private の repository が無制限で $0。private の collaborator の上限は今回の出典で確かめていない。Codex の marketplace 取り込みは workspace admin が行い、個人プランでの private plugin の利用は出典に記載が無い / fit=G2: repository の閲覧権限を持つ人だけが取得できる。G3: 権限の正本は GitHub 側になり、管理 UI から変えるには GitHub の権限を操作する別の連携が要る / pros=Claude Code と Codex の両方が GitHub の marketplace を正式に扱う, 配布物の版と履歴が git に残る / cons=権限の正本が GitHub と管理 UI の 2 か所に分かれる, Codex では workspace admin による取り込みが前提で、個人単位の割当ては出典に記載が無い, marketplace の entry に対象者の欄が無く、対象者ごとに marketplace を分ける必要がある / risks=GitHub の権限と管理 UI の権限がずれると、片方だけ外れた人が残る, Codex で private repository の credential をどう扱うかは出典に記載が無い / lock-in=中。GitHub に依存する / ops=中。GitHub の権限操作と marketplace の分割が要る / evidence=https://code.claude.com/docs/en/plugin-marketplaces, https://code.claude.com/docs/en/plugins/host-marketplace, https://learn.chatgpt.com/docs/enterprise/plugin-management, https://docs.github.com/en/get-started/learning-about-github/githubs-plans, https://github.com/pricing<br>opt-b:プラグインの archive を自前の Worker から配り、管理 UI が発行した token で取得を許可する / cost=free 0 USD/monthly (TCO: Workers Free の範囲で 0 USD。Worker を通るリクエストは 1 日 100,000 件の上限に数えられる) / free=Workers Free は 1 日 100,000 リクエスト・CPU 10 ms/リクエスト。静的アセットは 20,000 ファイル・1 ファイル 25 MiB まで / fit=G2: 管理 UI が許可した人だけが archive を取得できる。G3: 配布の権限も MCP と同じ権限データで管理できる。Codex は同じ仕組みを出典で確かめられていない / pros=権限の正本を MCP の認可と同じ 1 か所にまとめられる, 無料枠の範囲で動く, archive を sha256 で固定できる / cons=Claude Code では headersHelper (v2.1.238 以降) を使い、entry に "strict": false を付ける必要がある, Codex のプラグインを同じ方法で配れるかは出典で確かめていない / risks=token が利用者の機械に残るため、漏えい時は失効させる運用が要る, Codex の利用者には別の導入経路 (config.toml へ MCP を直接設定) を案内することになる / lock-in=低から中。Workers に依存するが、配布物は通常の archive / ops=中。archive の生成・digest の管理・token の運用が要る / evidence=https://code.claude.com/docs/en/plugin-marketplaces, https://code.claude.com/docs/en/mcp, https://developers.cloudflare.com/workers/platform/limits/, https://learn.chatgpt.com/docs/enterprise/plugin-management<br>opt-c:GitHub の public repository (harness-dev) を marketplace にし、当面は誰でも取得・閲覧できる。利用は MCP の認可 (E6・E10・E8 の3点の確認) で止める (一時的な段階) / cost=free 0 USD/monthly (TCO: GitHub Free は $0 で public repository を無制限に使える (2026-11-25T09:59:29Z〜09:59:48Z に確認)。repo は既に public で marketplace.json が2つあるので、追加の配布基盤も運用費も要らない) / free=GitHub Free の public repository は無制限・$0。配布側に上限は無く、利用の可否は MCP の認可 (Workers Free の範囲) に従う / fit=G2: 権限の無い人はプラグインを入れても、MCP の3点の確認で利用を拒否される。ただし「権限の与えられた人物だけインストールできる」(§8・O2) は当面満たさない。G3: 誰が使えるかの正本は E7・E10 の1か所だけで、GitHub 側に権限を持たない。Claude Code と Codex で同じ public repository を add できる / pros=既存の public repository と、Claude Code 用・Codex 用の marketplace.json をそのまま使え、配布の基盤を新しく持たない, Claude Code は GitHub の repository を marketplace として add でき、Codex CLI も GitHub shorthand と Git URL を add できるので、両方で同じ手順にできる, 権限の正本が E7・E10 の1か所だけになり、GitHub との二重管理が生じない, 0 USD で、token の発行・失効や archive の生成の運用が要らない / cons=インストールは誰でもできる。§8・O2 の導入の制限を当面満たさない, プラグインに含めた skill や prompt は誰でも読め、複製できる / risks=プラグインに secret や利用者の情報を誤って含めると、公開される, 制限付きの配布へ移る時期と方式が未決のまま、公開の状態が長く続く, 配布の可用性を GitHub に依存する / lock-in=低から中。配布は GitHub に依存するが、marketplace.json と git の構成は他の配布方式へ持ち出せる / ops=低い。main への push だけで配布物が更新される / evidence=https://code.claude.com/docs/en/plugin-marketplaces, https://learn.chatgpt.com/docs/enterprise/plugin-management, https://learn.chatgpt.com/docs/developer-commands?surface=cli, https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization, https://docs.github.com/en/get-started/learning-about-github/githubs-plans, https://github.com/pricing | opt-b — §8 は、権限の与えられた人だけがインストールできることを求めている。G3 は、その権限を管理 UI で運用することを求めている。opt-b なら、配布の権限を MCP の認可と同じデータで扱え、管理 UI で 1 か所を変えれば両方に効く。無料枠にも収まる。opt-a は Claude Code と Codex の両方で正式な経路を持つ一方、権限が GitHub と管理 UI に分かれ、Codex では workspace admin が前提になる。opt-c は §8 を満たさない (注意: [Round N 以後は対象外: Worker から配らない] Codex のプラグインを opt-b と同じ方法で配れるかは出典で確かめていない。Codex の利用者には、config.toml へ MCP を直接設定する経路を併記する, headersHelper は Claude Code v2.1.238 以降が必要で、別 origin への redirect では header が落ちる, [選択後の確認 2026-11-24T13:36:18Z] Codex CLI の `codex plugin marketplace add` は GitHub shorthand に加え HTTP / HTTPS / SSH の Git URL と local marketplace root を受け付ける (https://learn.chatgpt.com/docs/developer-commands?surface=cli)。private repo と credential の扱いは記載が無い。Codex でも public repository を GitHub shorthand で add する。[Round N 以後は対象外] 以前はこの後に、Worker が token 付きで配る archive を local marketplace root として add する経路を基本とすると書いていた。Worker から配らないと決めたため、この経路は使わない, [Round M2 2026-11-25T09:54:06Z] 利用者は、一時的な段階として opt-c (a の仕組みを public の公開範囲で使う) を選んだ。AI の推奨 (opt-b) とは異なる。[Round O で改めた] E11 (配布 token) は qa-ro-domain-model で削除した [Round P2 の注記] 「一時的な段階」は Round M2 の時点の語である。appr-004 以後は、user_decision の注記のとおり制限付きの配布へ移る段階は無くなり、opt-c がプラグインの経路の配布方式として続く (cav 4), [Round N〜N4 で決着、追跡事項を閉じる] 以前は「制限付きの配布 (opt-b、または opt-a の private) へ移る時期と方式は未決で、追跡事項として残す。G2 の「導入」の制限は、その移行で満たす到達点として変えない」と書いていた。appr-004・appr-005 で承認した上位概念は、G2 の権限の確認を MCP の経路だけに掛け、scope.out に「public な repo からプラグインを直接導入する経路を制限すること」「Worker からのプラグイン配布」「プラグインの経路の利用を止めること」を入れた。そのため制限付きの配布へは移らず、opt-c はプラグインの経路の配布方式として続く, [Round N〜O 2026-11-25] 利用者は qa-rn-channel-separation で、プラグインの経路 (プラグインを導入した人が使う) と MCP の経路 (MCP にログインした人だけが使う) を、同じ repository・同じプラグインから作る別の仕組みとして切り離した。プラグインの経路は取り消せない (導入した人の手元に残り、権限に関係なく使える)。そのため、契約の終わりに止める必要がある相手には MCP の経路だけを渡す, [Round N 以後の注記] AI の推奨 (opt-b) は「導入も権限を与えた人だけに絞る」前提 (旧 §8・旧 G2) に立っていた。この前提は appr-004 で MCP の経路だけの要件に改めたので、今の上位概念では opt-b の配布の仕組み (archive・digest・配布 token) は要らない [Round P3 の注記] opt-c の goal_fit・cons と comparison_basis にある「§8・O2」の導入の制限も、同じく appr-004 より前の O2 の書き方である。今の O2 は「権限の無い人と、権限を取り消した人による MCP の利用を成功させない」で、opt-c はこれを満たす; confidence=medium; checked=2026-11-25T09:59:48Z) | opt-c @ 2026-11-25T09:54:06Z | G1, G2, G3 | `plugins/system-spec-harness/skills/ref-system-design-knowledge/references/ddd.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/cloud-architecture-patterns.md#中核概念` |
| dec-worker-topology | プラグインごとの MCP を Cloudflare Workers にどう配置するか | confirmed | opt-a:プラグインごとに MCP の Worker を 1 つずつデプロイする / cost=free 0 USD/monthly (TCO: Workers Free の範囲で 0 USD) / free=Workers Free は Worker 100 個まで、1 日 100,000 リクエスト・CPU 10 ms/リクエスト / fit=G1: プラグインごとに MCP の URL ができ、§5 のディレクトリごとの導入と単位が一致する。G4: Harness Creator が 1 プラグイン = 1 Worker の雛形を生成すればよい / pros=デプロイと障害がプラグインごとに独立する, §5 のディレクトリ単位の導入と 1 対 1 に対応する / cons=認可の設定が Worker の数だけ重複する, Free は Worker 100 個までで、プラグイン数が増えると上限に近づく / risks=Worker ごとに認可の設定がずれると、一部だけ穴が開く, claude.ai の Free は custom connector が 1 つまでなので、モバイルでは 1 プラグインしか使えない / lock-in=中。Workers に依存する / ops=中。Worker の数だけデプロイと監視の対象が増える / evidence=https://developers.cloudflare.com/workers/platform/limits/, https://developers.cloudflare.com/agents/guides/remote-mcp-server/, https://claude.com/docs/connectors/custom/remote-mcp<br>opt-b:1 つの Worker に全プラグインの MCP を載せ、path (/<plugin>/mcp) でプラグインごとに分ける / cost=free 0 USD/monthly (TCO: Workers Free の範囲で 0 USD) / free=Workers Free は 1 日 100,000 リクエスト・CPU 10 ms/リクエスト・メモリ 128 MB を全プラグインで共有する / fit=G1: プラグインごとに MCP の URL ができる。G4: Harness Creator はプラグインの登録を 1 つの Worker へ追加すればよい / pros=認可と権限確認の実装が 1 か所で済む, Worker 数の上限に当たらない / cons=全プラグインが同じデプロイ単位になり、1 つの変更で全体を出し直す, CPU 10 ms とメモリ 128 MB を全プラグインで共有する / risks=1 つのプラグインの不具合が他のプラグインの MCP も止める, claude.ai の Free は custom connector が 1 つまでなので、URL をプラグインごとに分けるとモバイルでは 1 プラグインしか使えない / lock-in=中。Workers に依存する / ops=低から中。デプロイ対象は 1 つだが、変更の影響範囲が広い / evidence=https://developers.cloudflare.com/workers/platform/limits/, https://developers.cloudflare.com/agents/guides/remote-mcp-server/, https://claude.com/docs/connectors/custom/remote-mcp | opt-b — 前回 (qa-r5-worker-topology の時点) は、§1・§5 のプラグイン単位・ディレクトリ単位と 1 対 1 に対応する opt-a を推した。Round M でドメインモデル (qa-rg2-domain-model) を起点に考え直し、opt-b に改めた。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かを確かめる3点の確認は、全プラグインに共通する1つの規則である。opt-b ならこの規則と認可を1か所で守れる。opt-a では同じ確認と権限 DB への接続設定を全 Worker でそろえる必要があり、1つでも古い実装が残るとそこが許可の抜け道になる。プラグインごとの URL (/<plugin>/mcp) は opt-b でも分かれるので、§5 の導入の単位は保てる (注意: 両案とも、claude.ai の Free は custom connector が 1 つまでという制限を受ける。モバイルで複数プラグインを使うなら、Team 以上のプランか、複数プラグインを 1 つの入口に束ねる別の構成が要る。Round O (qa-ro-mobile-tools) でモバイルと claude.ai でも tool を使えるようにしたため、この制限は外部の利用者の体験に直接効く [Round P3] resource をプラグインごとの URL にしたので、接続するプラグインの数 P は KV の書込み (U×C×P×2÷7) にも効く。P が10を超える見込みになったら、束ねた入口を利用者に問い直す, 1 つのプラグインの tool の不具合や deploy の失敗が全プラグインに及ぶ。入口 (/<plugin>/mcp) は薄い adapter にして、3点の確認の規則を内側に1つだけ置き、deploy の前の試験で全プラグインを確かめる, CPU 10 ms とメモリ 128 MB を全プラグインで共有する。[Round O で改めた] 以前は「10 ms に収まらない重い処理は Worker に置かない」と書いていた。利用者は qa-ro-heavy-script で b (分割して何回かの呼び出し) を選んだので、10 ms に収まる何回かの呼び出しに分け、途中の状態は D1 か呼び出し側が持つ継続用の token に置く。分けられないものは、G4 の一覧で MCP の経路から外す。各段で CPU 時間をパリティ試験で測る [Round P2 で改めた] 途中の状態は D1 に置かず、呼び出し側が持つ署名付きの token だけに置く。分ける基準は workerd で測った CPU 8ms (10ms から 2ms の余裕を引いた値)。分ける仕組みは、パリティ試験で 8ms を超える script が見つかったときだけ作る [Round P3 で改めた] 8ms は1呼び出し全体 (固定費と冷えた isolate を含む) の予算で、script に使えるのは「8ms − 測った固定費」。分ける回数は3以下、token は512文字以内 (仮置き) とし、超えるものと、副作用があって予算を超えるものは G4 の一覧に載せる。分ける仕組みを作るときは、token の案を、D1 に状態を置く案や MCP の tasks と比べ直す, [Round N〜O 2026-11-25] Worker はプラグインを配らず、archive を持たない (qa-rn-channel-separation)。MCP の tool は TypeScript で Worker の中で動かす (qa-rn-script-runtime)。手元のファイルや git を扱う script と hook は MCP の経路で提供しない (qa-rn2-local-file-script)。Worker は推論せず、推論は利用者の Claude Code・Codex の契約で行う (qa-rn-inference・C5), [無料枠の設計条件] 分割した処理の途中の状態を D1 に置くと、D1 Free の書込み 10 万行/日 (00:00 UTC にリセット) を、権限の確認・監査ログの書込みと分け合う。1 回の分割で書く行数を設計で数え、パリティ試験で測る。継続用の token は認可の代わりにならず、各段でも OAuth と3点の確認を通す (qa-ro-heavy-script) [Round P2 で改めた] 途中の状態を D1 に置かないので、この書込みは生じない。D1 の書込みは、監査の行 (1呼び出し2行) とその削除だけになる, [無料枠の設計条件] Worker の isolate は複数の呼び出しで使い回されるので、module の top level に利用者ごとの値を置かない。MCP の handler は呼び出しの間で状態を持たない形 (stateless な createMcpHandler) にする (qa-ro-heavy-script); confidence=medium; checked=2026-11-24T13:27:38Z) | opt-b @ 2026-11-25T08:32:26Z | G1, G4 | `plugins/system-spec-harness/skills/ref-system-design-knowledge/references/ddd.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/clean-architecture.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/site-reliability-engineering.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/cloud-architecture-patterns.md#中核概念` |
| dec-permission-store | 利用者・権限・プラグインの公開状態を保存するデータストアをどれにするか | confirmed | opt-a:Cloudflare D1 (SQLite 系の DB) に保存する / cost=free 0 USD/monthly (TCO: D1 Free の範囲で 0 USD) / free=D1 Free は database 10 個・1 個 500 MB・account 合計 5 GB・読み取り 500 万行/日・書き込み 10 万行/日・1 呼び出し 50 クエリ。Time Travel は 7 日 / fit=G2: 利用者と権限を表で持ち、条件で絞り込める。G3: 管理 UI の一覧・検索・変更にそのまま使える。キットの better-auth-google-gate も D1 を前提にしている / pros=表と SQL で権限を扱え、管理 UI の一覧や検索に向く, Better Auth の保存先として使える (KV は使えない), Time Travel で 7 日以内へ戻せる / cons=日次の上限に達すると、その日は D1 へクエリできなくなる, schema の migration を管理する必要がある / risks=読み取りが多いと 500 万行/日の上限に近づく, migration の誤りで管理 UI と MCP の両方が止まる / lock-in=中。SQLite 系なので移行先の選択肢はあるが、D1 の API に依存する / ops=中。migration と上限の監視が要る / evidence=https://developers.cloudflare.com/d1/platform/limits/, https://developers.cloudflare.com/d1/platform/pricing/, https://www.better-auth.com/docs/guides/cloudflare<br>opt-b:Workers KV (key-value ストア) に保存する / cost=free 0 USD/monthly (TCO: KV Free の範囲で 0 USD) / free=KV Free は読み取り 100,000 回/日・書き込み 1,000 回/日・同一 key への書き込みは毎秒 1 回・保存容量 1 GB / fit=G2: 利用者ごとの権限を key で引ける。G3: 一覧や条件検索は自分で索引を作る必要がある / pros=読み取りが速く、読み取り中心の用途に向く, schema の migration が要らない / cons=書き込みは 1,000 回/日までと少ない, 一覧や条件検索に向かない, Better Auth の保存先には使えない / risks=権限の取消が即座に効かない, 書き込みの上限に達すると、その日は権限を変更できない / lock-in=中。KV の API に依存する / ops=低から中。索引の自作と上限の監視が要る / evidence=https://developers.cloudflare.com/kv/platform/limits/, https://www.better-auth.com/docs/guides/cloudflare | opt-a — G3 の管理 UI は、利用者と権限の一覧・検索・変更を必要とし、表と SQL で扱える D1 が向く。キットの better-auth-google-gate も D1 を前提にしており、Better Auth の公式手引きは KV を保存先に使えないとしている。権限の取消を確実に効かせる点でも、結果整合の KV より D1 が適する (注意: D1 の日次上限に達するとその日はクエリできないので、読み取りの多い権限確認には短時間の cache を検討する [Round P2 で改めた] cache は持たない。取消を次の呼び出しから効かせる (G2・qa-rf-revoke-timing a) ため、3点確認は毎回 primary を読む。読み取りは1呼び出しあたり数行で、無料枠 (500万行/日) より十分小さい。日次上限には usage_daily の7割の警告で先に気付く [Round P3 で改めた] 前もって気付けるのは保存量だけで、書込み・読み取りの日次上限には翌日の usage_daily で気付く。その日の拒否は T8 の受け入れた残る危険とする, OAuth の token の保存には workers-oauth-provider が KV (OAUTH_KV) を使う。権限の正本は D1、token は KV という分担になる, [選択後の確認 2026-11-24T13:36:18Z] D1 Free の rows read は 500 万行/日で、クエリが走査した行数で数える。index を定義すると読み取り行数が減り、index 付きの列への書込は index 分の rows written が加わる。日次上限は 00:00 UTC にリセットされる (https://developers.cloudflare.com/d1/platform/pricing/)。権限確認の列には index を張り、走査行数を監視する; confidence=high; checked=2026-11-24T13:27:38Z) | opt-a @ 2026-11-25T08:32:26Z | G2, G3 | `plugins/system-spec-harness/skills/ref-system-design-knowledge/references/ddd.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/cloud-architecture-patterns.md#中核概念` |
| dec-mcp-capabilities | プラグインごとの remote MCP server が、Claude Code と Codex へどの MCP 機能 (tools / prompts / resources) の形で skill の内容を提供するか | confirmed | opt-a:汎用の tools だけを出す (list_skills / get_skill / get_reference) / cost=free 0 USD/monthly (TCO: Workers Free の範囲で 0 USD。1 回の利用で一覧と取得の 2 回以上の呼び出しになり、1 日 100,000 リクエストの枠を消費する) / free=Workers Free は 1 日 100,000 リクエスト・CPU 10 ms/リクエスト。Claude Code の MCP tool 出力は既定で最大 25,000 tokens / fit=G1: 両クライアントの文書が記載する tools だけを使うので、同じ機能を両方で使える。G2: tool の中で認可文脈を見て、許可された skill だけを返せる。G4: skill を足しても tool の一覧が変わらないので、雛形をそのまま繰り返せる / pros=Codex の文書が記載する機能 (tools) だけで構成でき、両クライアントで同じ機能になる, skill を追加しても MCP の tool 一覧が変わらない, 認可の確認を 3 つの tool に集約できる / cons=モデルが一覧→取得の順に複数回呼ぶので、呼び出し回数が増える, Claude Code の slash command や @ mention としては見えない, 大きな skill は 25,000 tokens の出力上限に掛かるため、分割して返す実装が要る / risks=tool の説明文が汎用的なので、モデルが適切な skill を選べるかは一覧の書き方に左右される / lock-in=低い。MCP の tools は両クライアントの標準機能 / ops=低い。tool の定義は固定で、skill の追加は配布データの更新だけ / evidence=https://learn.chatgpt.com/docs/extend/mcp?surface=cli, https://code.claude.com/docs/en/mcp, https://developers.cloudflare.com/agents/guides/remote-mcp-server/, https://developers.cloudflare.com/workers/platform/limits/<br>opt-b:opt-a の tools に加えて、MCP の prompts と resources も出す / cost=free 0 USD/monthly (TCO: Workers Free の範囲で 0 USD。tools の呼び出しに加え、Claude Code からの prompts / resources の取得がリクエスト数に加わる) / free=Workers Free は 1 日 100,000 リクエスト・CPU 10 ms/リクエスト。Claude Code の MCP tool 出力は既定で最大 25,000 tokens / fit=G1: Claude Code では skill を `/servername:promptname (MCP)` や @ mention で直接呼べる。Codex の文書には prompts と resources の記載が無く、Codex では tools だけが使える前提になる。G4: prompts と resources の定義も skill ごとに生成する必要がある / pros=Claude Code の利用者は skill を slash command や @ mention で直接呼べる, Claude Code は resources の一覧と読み取りの tool を自動で用意する, tools も出すので、Codex でも opt-a と同じ機能は使える / cons=Codex の文書に prompts と resources の記載が無く、クライアントによって使える機能が変わる, 認可と試験の対象が 3 経路に増える, skill の追加ごとに prompts と resources の定義も変わる / risks=Codex が prompts と resources をどう扱うかは、今回の出典では確かめていない / lock-in=低い。MCP の標準機能 / ops=中。3 経路の定義と認可を保つ / evidence=https://code.claude.com/docs/en/mcp, https://learn.chatgpt.com/docs/extend/mcp?surface=cli, https://developers.cloudflare.com/agents/guides/remote-mcp-server/, https://developers.cloudflare.com/workers/platform/limits/<br>opt-c:skill ごとに専用の tool を出す (例: run_<skill名>) / cost=free 0 USD/monthly (TCO: Workers Free の範囲で 0 USD。1 回の利用は 1 回の呼び出しで済みやすい) / free=Workers Free は 1 日 100,000 リクエスト・CPU 10 ms/リクエスト。Claude Code の MCP tool 出力は既定で最大 25,000 tokens / fit=G1: tools だけなので両クライアントで使える。G2: tool 単位で許可を分けられ、Codex 側も `enabled_tools` / `disabled_tools` で絞れる。G4: skill の追加ごとに tool の定義が増え、雛形の生成物が skill 数に比例する / pros=tool の説明文が skill に固有なので、モデルが選びやすい, 1 回の呼び出しで目的の skill に届きやすい, Codex の `enabled_tools` / `disabled_tools` で tool 単位に絞れる / cons=skill を足すたびに MCP の tool 一覧が変わる, tool の説明文がクライアントの文脈を消費し、skill 数に比例して増える, 認可の確認箇所が skill 数だけ増える / risks=skill 数が多いプラグインでは、tool の数がクライアント側でどう扱われるかを確かめる必要がある (今回の出典では上限を確かめていない) / lock-in=低い。MCP の標準機能 / ops=中から高。tool の定義を skill の数だけ保つ / evidence=https://learn.chatgpt.com/docs/extend/mcp?surface=cli, https://code.claude.com/docs/en/mcp, https://developers.cloudflare.com/agents/guides/remote-mcp-server/, https://developers.cloudflare.com/workers/platform/limits/ | opt-a — C3 は Codex と Claude Code の両方で同じ機能を使えることを求めている。Codex の文書が記載する MCP の機能は tools だけなので、tools だけで構成する opt-a と opt-c が両方で同じになる。そのうち opt-a は、skill を追加しても tool の一覧と認可の確認箇所が変わらず、G4 の量産で雛形をそのまま繰り返せる。opt-b は Claude Code での使い勝手が良いが、クライアントによって機能が変わる。opt-c は選びやすさで勝るが、skill 数に比例して定義と認可の箇所が増える (注意: Claude Code の MCP tool 出力は既定で最大 25,000 tokens なので、get_skill と get_reference は大きな内容を分割して返す [Round P2] prompts/get も、いつも読む references を合わせて 25,000 tokens 以内に収まる分だけ本文に含め、超える分は get_reference で読む。build で同梱した後の大きさが 64MiB を超えたら build を失敗にする [Round P3 で改めた] get_skill と prompts/get は、本文といつも読む references (read_when に「常に」「必ず」「最初」「always」を含むもの) を1回で返し、1回の応答を 10,000 tokens (警告の閾値) 以下かつ 50,000 文字未満に収める (超えるなら anthropic/maxResultSizeChars を宣言する)。超える分は get_reference で読む。skill の一覧は server instructions に入れる。MCP の revision は 2025-11-25 (SDK 2.4.0) に合わせ、2026-07-28・Skills over MCP (beta)・MCP の tasks は再評価の条件にする [Round P4 で改めた] 収まらない分は、通常は get_reference に回す。anthropic/maxResultSizeChars の宣言は、get_reference に回せない場合の予備の手段とする, [Round N〜N2 で改めた] 以前は「remote MCP は利用者の手元のファイルに触れないため、skill が使う script はプラグイン側 (local) に残す」と書いていた。今は、MCP の経路の script を Worker の中で動かし (qa-rn-script-runtime)、手元のファイルや git を扱う script と hook は MCP の経路で提供しない (qa-rn2-local-file-script)。プラグインの経路では、script は今までどおり手元で動く, Codex が prompts と resources に対応しないとは文書に書かれておらず、記載が無いだけである。対応が確認できたら opt-b を追加で検討できる, [AI の解釈 (後続の plan で確かめる)] script を Worker で動かすので、list_skills・get_skill・get_reference に加えて、script を呼ぶ tool が要る。tool の名前と形は後続の設計で決める。認可の確認箇所は 1 つ増える; confidence=medium; checked=2026-11-24T13:40:03Z) | opt-b @ 2026-11-24T14:05:19Z | G1, G2, G4 | `plugins/system-spec-harness/skills/ref-system-design-knowledge/references/api-design-patterns.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念` |
| dec-script-runtime | プラグインの script (Python と JavaScript) を Cloudflare の Worker でどう動かすか | confirmed | opt-a:言語ごとに Worker を分ける: JavaScript の script は MCP 本体 (TypeScript) の Worker で、Python の script は内部の Python Worker で動かし、service binding で結ぶ / cost=free 0 USD/monthly (TCO: Workers Free の範囲で 0 USD。言語の書き換えは要らない。Worker で動かない script (subprocess・fcntl・ブラウザ操作など) の改修と、2 つの実行環境の保守が工数) / free=Workers Free は 1 日 100,000 リクエスト・CPU 10 ms/リクエスト・メモリ 128 MB (WebAssembly の割当てを含む)・Worker 非圧縮 64 MiB・Worker 100 個。service binding の呼び出しはサブリクエストの上限に数え、1 リクエストあたり Worker の起動は最大 32。追加のリクエスト料金はかからない / fit=G1: Python と JavaScript の script を今の言語のまま Worker から実行できる。G4: Harness Creator は script の言語で載せ先を決めるだけで、書き換えを生成しなくてよい / pros=Python 555 本と JavaScript 58 本のどちらも言語を書き換えずに済み、プラグインと MCP で正本が 1 つずつに保たれる, 認可の部品 (workers-oauth-provider は TypeScript) と JavaScript の script が同じ Worker に載る, service binding は公開 URL を経ず、追加のリクエスト料金がかからない / cons=内部の Worker が 1 つ増える。確定済みの dec-worker-topology (公開する入口を 1 つの Worker にして path で分ける) に、公開しない Worker を 1 つ足す形になる, Python と JavaScript の 2 つの実行環境 (pywrangler と wrangler、Pyodide の更新) を保つ, Python Workers の制約 (threading・fcntl などは使えない。subprocess は記載が無い) は残る / risks=Free で service binding が使えることは明記されていない (Free と Paid の両方に当てはまる Limits の節が、Worker 間の呼び出しに使うよう案内している), service binding の呼び出しがサブリクエスト 50 と内部宛 1,000 のどちらに数えられるかは記載が無い, Pyodide で CPU 10 ms/リクエストに収まるかは確かめていない, ブラウザ (Chrome) を操作する JavaScript 6 本は、Worker ではそのままでは動かない見込み / lock-in=中。Python Workers と service binding に依存する。script 自体は通常の Python と JavaScript のまま / ops=中。2 つの Worker のデプロイと、Pyodide の更新 (compatibility date) への追従 / evidence=https://developers.cloudflare.com/workers/languages/python/, https://developers.cloudflare.com/workers/languages/python/stdlib/, https://developers.cloudflare.com/workers/languages/python/ffi/, https://developers.cloudflare.com/workers/runtime-apis/bindings/service-bindings/, https://developers.cloudflare.com/workers/platform/pricing/, https://developers.cloudflare.com/workers/platform/limits/, https://github.com/cloudflare/workers-oauth-provider/releases<br>opt-b:すべて TypeScript にそろえる: Python の script を書き換え、MCP 本体の Worker 1 つで JavaScript とともに動かす / cost=free 0 USD/monthly (TCO: Workers Free の範囲で 0 USD。Python 555 本の書き換えと、プラグイン側の Python 版との二重保守が工数) / free=Workers Free は 1 日 100,000 リクエスト・CPU 10 ms/リクエスト・メモリ 128 MB (WebAssembly の割当てを含む)・Worker 非圧縮 64 MiB・Worker 100 個 / fit=G1: Worker 1 つで全 script を動かせる。G4: Harness Creator が Python の script から TypeScript 版も生成する仕組みが要り、量産の対象が増える / pros=実行環境と Worker が 1 つで済み、確定済みの dec-worker-topology とそのまま一致する, Python 固有の制約 (threading・stdlib の欠落・package 対応) を受けない, service binding が要らず、その上限や Free での可否を気にしなくてよい / cons=Python 555 本を書き換える工数が掛かる, プラグイン側の Python と MCP 側の TypeScript の 2 つを保つことになり、内容がずれうる, 新しいプラグインを作るたびに TypeScript 版も作る必要がある / risks=Python 版と TypeScript 版の結果が一致することを試験で保つ仕組みが要る, ブラウザ (Chrome) を操作する JavaScript 6 本は、Worker ではそのままでは動かない見込み / lock-in=低い。TypeScript は Worker の標準 / ops=高い。2 言語の script を保つ / evidence=https://developers.cloudflare.com/workers/platform/limits/, https://developers.cloudflare.com/workers/languages/python/, https://github.com/cloudflare/workers-oauth-provider/releases<br>opt-c:Cloudflare Containers で通常の Python と Node.js をそのまま動かす / cost=paid 5 USD/monthly (TCO: Free プランでは使えず、月 5 USD の Workers Paid が前提。含まれる量 (Memory 25 GiB-hours・CPU 375 vCPU-minutes・Disk 200 GB-hours/月) を超えると従量課金) / free=Free プランでは使えない (料金表の Free は N/A) / fit=G1: subprocess やファイル書込を含め、手元とほぼ同じ形で両言語の script を動かせる。G4: script をそのまま載せられる。ただし C2 (Cloudflare は無料プランの範囲) に反する / pros=subprocess・ファイル書込・threading を含め、通常の Python と Node.js がそのまま動く, script の改修がほぼ要らない, Worker の CPU 10 ms の制約を受けない / cons=月 5 USD の Workers Paid が必要で、C2 (無料プラン) に反する, container の起動と管理の手間が加わる, 従量課金の上限を見張る必要がある / risks=利用が増えると含まれる量を超えて課金が増える / lock-in=中。Cloudflare Containers に依存する。container image 自体は持ち出せる / ops=中。image の更新と container の管理 / evidence=https://developers.cloudflare.com/containers/pricing/, https://developers.cloudflare.com/workers/platform/limits/ | opt-a — C2 は Cloudflare を無料プランの範囲で使うことを求めており、Workers Paid が前提の opt-c はこれに反する。残る opt-a と opt-b はどちらも 0 USD である。opt-a は Python と JavaScript の script をどちらも言語を変えずに載せられ、プラグインと MCP で正本が 1 つずつに保たれる。G4 で Harness Creator が script の言語で載せ先を決めるだけで済む点も有利である。opt-b は Worker と実行環境が 1 つで済み dec-worker-topology とそのまま一致するが、Python 555 本の書き換えと 2 言語の保守が続く。なお「Python にそろえる」案は候補にしていない。MCP 本体は認可の部品 (TypeScript) を使うため JavaScript の Worker になり、JavaScript を Python へ書き換えても 2 つの実行環境が残るからである。実測 (tests を除く plugins/ 配下): Python は 23 プラグインに 555 本 (subprocess 93 本・ファイルへ書く 168 本・git 17 本・fcntl などを import する 14 本)。自作の JavaScript は 4 プラグイン (flyer-studio・slide-report-generator・system-briefing-book・x-longpost-creator) に 58 本 (child_process 9 本・ファイルへ書く 24 本・ブラウザを操作する 6 本)。このほか slide-report-generator の vendor に JavaScript が 53 本ある。 (注意: Free で service binding が使えることは明記されていない。最初の実装で、Free の account で MCP 本体から Python Worker を呼べることを確かめる [Round P2 の注記] この注意点は推奨 (opt-a、Python Worker) を前提にしたもの。利用者は opt-b (TypeScript) を選んだので、確かめる必要は無くなった, CPU 10 ms/リクエストに収まるかは出典で確かめていない。最初の実装で代表的な script を Python Workers で動かして CPU 時間を測る。[Round O] 収まらない script は、分割して何回かの呼び出しにする (qa-ro-heavy-script) [Round P2 の注記] 前半は opt-a (Python Workers) を前提にしたもの。opt-b では TypeScript の script を workerd で測り、8ms を超えるものを分ける (qa-ro-heavy-script) [Round P4 の注記] P3 で改めたとおり、8ms は1呼び出し全体 (固定費を含む) の予算で、script に使えるのは「8ms − 測った固定費」。分ける対象は、この予算を超える script である。3回以下に分けても予算に収まらないもの、副作用があって予算を超えるもの、continuation token が512文字に収まらないものは、MCP の経路から外して G4 の一覧に載せる (backend 章の3条件), 公開する入口は 1 つ (path で分ける形) のまま保ち、Python Worker は公開しない。dec-worker-topology の確定内容は変えず、内部に Worker を 1 つ足す [Round P2 の注記] この注意点は推奨 (opt-a、内部に Python Worker を足す) を前提にしたもの。利用者は opt-b を選んだので、内部の Worker は足さない, [Round N2 で改めた] 以前は「手元のファイルを扱う script は qa-rc-local-file-scripts の回答 (Worker の形にそろえる) に従い、入力を tool の引数で受け取り結果を返す形へ改める」と書いていた。利用者は qa-rn2-local-file-script で、手元のファイル・git を扱う script (Worker では動かないもの) を MCP の経路で提供しないと決めた。AI の解釈 (後続の plan で確かめる): 入力を引数で受け取り結果を返す形に直せる script は Worker で動かし、手元のファイル・git にどうしても触れる script は MCP の経路から外す。どちらに当たるかは G4 で Harness Creator が判定して一覧にする。ブラウザを操作する JavaScript 6 本の扱いは別に決める, [Round N〜O 2026-11-25] この決定 (TypeScript にそろえる) は両方の経路に掛かる。動かす場所は経路で違う。プラグインの経路では、script を利用者の手元で動かす (Node 22.18 以上で .ts を直接実行、qa-rc3-local-runtime・C4)。MCP の経路では、script を Worker の中で動かす (qa-rn-script-runtime)。以前の qa-ri-local-exec (MCP の tool が手元の同梱 server で script を実行する) は qa-rn-script-runtime に置き換えた [Round P3 の注記] opt-b の goal_fit の「Worker 1 つで全 script を動かせる」は、MCP の経路で動かせる script (手元のファイル・git を扱わず、1呼び出しの CPU 8ms の予算に、3回以下の分け方で収まるもの) に限る。それ以外は G4 の一覧に載せる [Round P4 の注記] P3 の注記の「3回以下の分け方で収まるもの」は、backend 章の3条件で読む。G4 の一覧に載せるのは、手元のファイル・git を扱う script と、3回以下に分けても予算に収まらないもの、副作用があって予算を超えるもの、continuation token が512文字に収まらないものである; confidence=medium; checked=2026-11-24T14:30:26Z) | opt-b @ 2026-11-24T14:52:21Z | G1, G4 | `plugins/system-spec-harness/skills/ref-system-design-knowledge/references/clean-code.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/test-strategy.md#中核概念`<br>`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/cloud-architecture-patterns.md#中核概念` |
