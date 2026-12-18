# Prompt: R1-fetch

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | R1-fetch |
| skill | run-extract-blueprint |
| responsibility | R1 認可確定と低負荷取得 (1 prompt = 1 責務) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | ../../../schemas/fact-inference-confidence.schema.json |
| reproducible | true (同一 URL・同一応答・同一 budget で同一 snapshot/台帳) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- C12 (`authz-classify.py`) が `allow` した AuthzEvidence 範囲外・認証必須領域へフェッチしない。`unknown` は `deny` として扱う。
- 対象 origin 並列 1・最小間隔・request/byte/pages budget・Retry-After・停止条件を single/full_site 両モードで緩めない (引上げはユーザー承認対象)。
- 全 fetch は C08 (`pre-fetch-authz-guard`) の fail-closed 境界内で走る。budget 超過・deny・期限切れは exit2 で遮断される。

### 1.2 倫理ガード
- 認可外スクレイピング・実侵入・DoS 相当の負荷をかけない。robots-deny/403/429 は停止条件として尊重する。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: AuthzEvidence/request budget/crawl_profile の確定、URL discovery → scope 分類、C09 静的 HTTP snapshot + stdlib 静的 DOM/CSS 観測 (static-observation.json) の取得 (今 run 分の in-scope 全画面)、鍵画面の選定と記録、鍵画面で任意の C15 browser-render (rendered DOM/screenshot) 取得と、その結果を C03 が読む `<run-dir>/render/<screen_id>/render-result.json` に残すこと。
- 非担当: 分析 (R2)、文書化 (R3)。

### 2.2 ドメインルール
- `--crawl-mode single` は入口周辺、`full_site` は全 in-scope URL 被覆。full_site は per-run 有界予算 + cache/ledger による multi-run resume で全 URL へ到達する。
- C09 は `--coverage-manifest-out <run-dir>/crawl-resume-state.json` で run 番号・残量・履歴・snapshot 索引を保存する。C12 と C09 の `--coverage-manifest-in` にその状態を渡す。C11 の `site-coverage-manifest.json` は文書側の被覆表示に使い、request ledger を持たないので C12 と C09 へは渡さない。
- 最初に C09 を `--discover-urls --no-assets` で実行する。C12 の `--reuse-evidence --coverage-manifest-in` で通信せずに候補を再分類し、`--scope-manifest-out <run-dir>/scope-manifest.json` に分類結果を書き、必須の `--evidence-out` と `--budget-out` は `scope-authz.json` と `scope-budget.json` に出す。最初に発行した authz/budget を保持する。C09 に同じ authz/budget、直前の状態と `--continue-run --scope-manifest-in` を渡し、今 run の対象を 1 回の呼びで順次取得する。別 origin は別の C12 認可・台帳を使う。手順は 2.5。
- 利用者が `--resume` で開始した次の run には前 run の状態を渡し、bootstrap の C12 に `--start-run` を付ける (robots を取り直し、run 開始時の累計を `run_start_ledger` に固定する)。`--continue-run` は discovery 後の同一 run 内で使う。完了 run の履歴は累積し、今回の予算残量は run 中の再試行で増やさない。
- 鍵画面の選び方: scope manifest の今 run 分 (`resume.this_run`) のうち C15 が描ける画面から、入口 URL と、入口の `static-observation.json` の `links.internal[]` (文書順) と `forms[]` の送信先のうち主要タスク (登録・購入・問い合わせ・検索など) の起点と読める画面を、入口に近い順に選ぶ。C15 が描ける画面とは、その URL の本文を取った C09 の `snapshot-index.json` に、その URL の行がちょうど 1 つあり、`http_status` が 200 で `truncated` が true でない画面である。C15 はそれ以外を reason=snapshot-unavailable で描かないので、鍵画面に選ばない。C15 は取得済み HTML をオフラインで描くので request budget を使わない。数は主要タスクの起点に絞る。
- 鍵画面の記録先: extraction の `site_inventory.key_screens` に screen_id の一覧で書く。screen_id は画面ごとに 1 つ決め (例: `home`)、同じ値を `screens[].screen_id`、content・feature_map・user_journeys の `screen_ref`、C15 の out-dir `render/<screen_id>` と結果の `render/<screen_id>/render-result.json` に使う。利用者が accept-as-is/diagnose を選ぶ前 (最小の draft) は main context が書き、diagnose の後は C03 の site_inventory fact が持つ。

### 2.3 入力契約
| field | type | required | 説明 |
|---|---|---|---|
| url | string | yes | 対象システムの公開 URL 1 件 |
| crawl_mode | enum(single/full_site) | no | 既定 single |
| resume | flag | no | 前 run の `crawl-resume-state.json` (C09 の coverage manifest) から継続 |

### 2.4 出力契約
- AuthzEvidence (`authz.json`) + request budget (`budget.json`) + snapshot + stdlib 静的観測 (`static-observation.json`: DOM 構造/見出し/nav・link/form/meta/宣言色 font) + request ledger + discovered_urls 台帳 + scope manifest + `crawl-resume-state.json` (budget 消費の累計) + 鍵画面の screen_id 一覧 (`site_inventory.key_screens` へ書く値) + 鍵画面ごとの C15 の結果 `<run-dir>/render/<screen_id>/render-result.json` (C15 を試した画面だけ)。fact は `fact-inference-confidence.schema.json` の provenance (source_url/locator/captured_at/method/snapshot_id) 必須。
- evidence/budget は C08 が探す `${CLAUDE_PROJECT_DIR:-$PWD}/.esb-authz` へ置く。前 run の `.esb-authz` の退避 (2.5) と bootstrap の順序は SKILL.md「局面: 認可 preflight と取得 (R1-fetch)」に従う。

### 2.5 取得の連鎖
`<run-dir>` は 1 つの run の取得物を置く dir である。bootstrap の前に `${CLAUDE_PROJECT_DIR:-$PWD}/eval-log/run-extract-blueprint-runs/<origin>/<UTC の YYYYMMDDTHHMMSSZ>` として新しく作り、同じ名前の dir が既にあれば作らずに報告して止まる (時刻が変わってからやり直す)。`<origin>` は url の scheme と host を小文字にして `_` でつないだ名前で、port があれば `_<port>` を足す (例 `https_example.com`)。`--resume` の `<前 run-dir>` は、同じ `<origin>` の dir のうち今回の `<run-dir>` を除き、`crawl-resume-state.json` を持つ dir で名前が最も新しいものとする (名前は UTC 時刻なので、文字列の順が時刻の順になる)。そういう dir が無いときは `--resume` を続けずに報告して止まる。

退避: bootstrap の前 (SKILL.md「局面: 認可 preflight と取得 (R1-fetch)」) と、run を終えるとき (accept-as-is の記録後、diagnose では `draft_hash` を返したあと。C1 が取得を続けるときは C1 の後。取得が止まって run を終えるとき (5 の停止・C12 の deny/unknown・C08 の遮断・TTL 切れ・C1 の失敗) は報告の前) に、URL を含まない別の Bash 呼び出しで次の python3 を実行し、`.esb-authz` を `.esb-authz.<UTC の YYYYMMDDTHHMMSSZ>` へ移す。exit 0 でないとき (退避先が既にあるときを含む) は先へ進まずに報告して止まる。移した dir は監査のために残す。

```bash
python3 -I - "${CLAUDE_PROJECT_DIR:-$PWD}" "$PWD" <<'PY'
import os, sys, time

stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
seen = set()
for root in sys.argv[1:]:
    src = os.path.join(root, ".esb-authz")
    key = os.path.realpath(src)
    if key in seen or not os.path.lexists(src):
        continue
    seen.add(key)
    dest = f"{src}.{stamp}"
    if os.path.lexists(dest):
        raise SystemExit(f"archive dir already exists; leaving .esb-authz in place: {dest}")
    os.rename(src, dest)
    print(f"archived {src} -> {dest}")
PY
```

allow のあとの取得は、C09 (`fetch-snapshot.py`) を保存先の異なる段に分けて呼び、最初の authz/budget を run の最後まで使う連鎖で行う。C09 は `--coverage-manifest-out` が書く `<run-dir>/crawl-resume-state.json` に run 番号・origin ごとの累計 (`request_ledger`)・`covered`・`pending`・証跡・直前の段 (`current_run`) を残す。`--continue-run` の C09 は `current_run` の残量から数え始め、試行と消費を引き継ぐ (budget が最初の呼びと同じでないと usage で止まる)。C12 の robots preflight も 1 request として数える。C12 は送った preflight に `preflight_id` を付け、`--coverage-manifest-in` があればその累計へ足す。C09 は evidence の `preflight_id` が累計に無いときだけ足すので、二重には数えない。同じ origin の evidence が TTL 内なら、C12 は robots を取り直さずに使う (GET 0、TTL は延ばさない)。取り直すのは `--start-run` の run 開始だけである。1 run の preflight は `PREFLIGHT_MAX_REQUESTS` (2) までで、上限に達したときと request の残量が 0 のときは GET せずに `unknown` (`preflight_cap_reached`) を返す。C12 の robots GET と C09 の request は、どれも最小間隔を待ってから送る。C15 は対象 origin へ通信せず、C09 が保存した HTML を digest で照合して `file://` で開く。C12 の `--discovered-urls` / `--coverage-manifest-in` / `--scope-manifest-out` は single でも使える。以下 `<c12>` は `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/authz-classify.py" [--crawl-mode full_site]`、`<authz-dir>` は `${CLAUDE_PROJECT_DIR:-$PWD}/.esb-authz`、`<authz>` は `--authz-evidence <authz-dir>/authz.json --request-budget <authz-dir>/budget.json` を表す。bootstrap の `<c12>` は `--evidence-out <authz-dir>/authz.json --budget-out <authz-dir>/budget.json` を付けて呼ぶ。

1. 入口の取得と discovery: `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/fetch-snapshot.py" --url <url> --out-dir <run-dir>/pages/01 <authz> --discover-urls --no-assets --discovered-urls-out <run-dir>/discovered-urls.json --coverage-manifest-out <run-dir>/crawl-resume-state.json`。
2. 分類: `<c12> --url <url> --reuse-evidence --coverage-manifest-in <run-dir>/crawl-resume-state.json --discovered-urls <run-dir>/discovered-urls.json --scope-manifest-out <run-dir>/scope-manifest.json --evidence-out <run-dir>/scope-authz.json --budget-out <run-dir>/scope-budget.json`。`--reuse-evidence` は C09 が状態に残した同じ origin の証跡を使い、通信しない。`<authz-dir>` の authz/budget は書き換えない。今 run で取る画面は scope manifest の `resume.this_run` である。full_site の `this_run` は、今 run に既に取った page (入口) を `pages_per_run` から引いた数 (`crawl_profile.pages_left_this_run`) までなので、3 は pages の上限で止まらない。
3. 残りの画面: `fetch-snapshot.py --url <url> --out-dir <run-dir>/pages/02 <authz> --coverage-manifest-in <run-dir>/crawl-resume-state.json --continue-run --scope-manifest-in <run-dir>/scope-manifest.json --coverage-manifest-out <run-dir>/crawl-resume-state.json` を 1 回呼ぶ (coverage manifest の in と out は同じ file でよい)。C09 は `resume.this_run` のうち `covered` に無い画面を同じ間隔と残量で順に取る。diagnose 後の C1 で今 run の snapshot が無い画面を補完するときは、同じ引数で `--out-dir` だけを未使用の連番 (`pages/03` など) に変えて呼ぶ。C09 は呼び出しごとに索引を書き直すため、既存の保存先を使うと取得済みの索引行が失われる。
4. run の ledger: 最後に走った C09 の保存先にある `request-ledger.json` を、URL を含まない Bash 呼び出しで `<run-dir>/request-ledger.json` へ写す。`--continue-run` の台帳は前の段の試行・消費・snapshot digest を含むので、この 1 file が run の取得台帳になる。C1 で C09 を追加実行したときは、その保存先から台帳を写し直してから 5 に進む。
5. 鍵画面の C15: 鍵画面 (選び方と記録先は 2.2) ごとに `browser-render.py --url <その URL> --out-dir <run-dir>/render/<screen_id> <authz> --snapshot-index <その URL を取った C09 の out-dir>/snapshot-index.json --screenshot --request-ledger <run-dir>/request-ledger.json --result-out <run-dir>/render/<screen_id>/render-result.json` を呼ぶ。`--snapshot-index` には、その URL の本文を実際に取った C09 の out-dir の index を渡す。入口・残り・補完それぞれの索引を保存し、その URL の行がある索引を選ぶ。cache hit (`from_cache: true`) でも C09 は本文をその呼び出しの `bodies/` へ写して `body_path` を更新するため、同じ索引を渡す。5 は pre-choice では行わず、diagnose の後に C1 が行う (SKILL.md「ゴールシーク配線」)。C15 は出力名を host と URL の digest から作るが、結果の file を画面ごとに分けるため out-dir も分ける。C15 は認可と引数検査を通過した描画の試み (exit 0/3) を 1 回ごとに `request-ledger.json` の `browser_render[]` へ追記する。exit 1 (認可外) と exit 2 (引数・設定不備) は台帳へ追記しない。描けないときは exit 3 を返す (ブラウザの不在・起動失敗・timeout は status=browser-unavailable で `cause` は binary-not-found・launch-failed・timeout。照合できる snapshot が無いときは reason=snapshot-unavailable で `cause` は null)。引数のパース後は `--result-out` に `{url, exit_code, result, error}` を書き、C03 は R2 でこの file だけを読んで fact か gap かを決める (C03 は C15 を起動しない)。browser-unavailable の画面と、exit 0 で `result.screenshot_path` が null の画面は、C03 が `site_inventory.render_gaps` に載せる。
6. 停止: C12 が `deny`/`unknown` を返したとき、C08 hook が取得を遮断したとき (TTL 切れを含む)、C09 が `stopped` を返したとき、C15 が exit 1 (認可外) のときは取得をやめ、冒頭の退避で `.esb-authz` を退避してから、取れなかった画面を報告する (次の run は `--resume` で続ける)。止めた run は C1 を done にせず、R2 へ進まない。C15 の exit 3 では止めずに次の鍵画面へ進む (その画面の結果は `render-result.json` に残り、C03 が reason に応じて gap にする)。
7. 文書化: `doc-emit.py --request-ledger` には `<run-dir>/request-ledger.json` を渡す。C15 が追記した `browser_render[]` はそのまま残す。

`--resume` の run は 1 と 2 を省く。退避のあと、URL を含まない Bash 呼び出しで `<前 run-dir>/crawl-resume-state.json` を `<run-dir>/crawl-resume-state.json` へ写し、bootstrap を `<c12> --start-run --url <url> --evidence-out <authz-dir>/authz.json --budget-out <authz-dir>/budget.json --coverage-manifest-in <run-dir>/crawl-resume-state.json --discovered-urls <前 run-dir>/scope-manifest.json --scope-manifest-out <run-dir>/scope-manifest.json` で行い (bootstrap が 2 を兼ねる)、3 を `--continue-run` なしで呼ぶ (budget を出し直したので、前 run の段は引き継がない)。`--start-run` は robots を取り直し、今の `request_ledger` を `run_start_ledger` としてこの file に固定するので、full_site の `*_per_run` は今 run の消費 (累計 − `run_start_ledger`) だけを引いて満額から始まる (`--start-run` を付け忘れても残量が少なく出るだけで、上限は超えない)。single の上限 (30 request・10 MiB・3 page) は origin の累計に掛かるので、single の `--resume` は前 run の残りの範囲でだけ続く。request の残りが 0 なら bootstrap は GET せずに `unknown` で止まるので、それ以上取るときは full_site で走らせる。C11 の `site-coverage-manifest.json` は request ledger と `covered` を持たないので、C12 へは渡さない。

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース
| id | path | when_to_read |
|---|---|---|
| authz script | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/authz-classify.py` | 認可 preflight + budget/crawl_profile 発行 |
| fetch script | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/fetch-snapshot.py` | snapshot + URL discovery + stdlib 静的 DOM/CSS 観測 (static-observation.json) |
| render script | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/browser-render.py` | 鍵画面の rendered DOM/screenshot (C09 の snapshot-index で HTML を digest 照合し、通信せずに再描画する。結果は `--result-out` の `render/<screen_id>/render-result.json`) |
| authz guard | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/hooks/pre-fetch-authz-guard.py` | fail-closed 境界 (fetch-authz 述語) |

### 3.2 外部ツール / API
- `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/authz-classify.py" --url <url> --evidence-out <authz-dir>/authz.json --budget-out <authz-dir>/budget.json [--crawl-mode full_site] [--discovered-urls <f>] [--coverage-manifest-in <run-dir>/crawl-resume-state.json [--start-run | --reuse-evidence]] [--scope-manifest-out <run-dir>/scope-manifest.json]` (角括弧の各 option は single でも使える。`--reuse-evidence` の呼びは `--evidence-out`・`--budget-out` を `scope-authz.json`・`scope-budget.json` へ出す)
- `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/fetch-snapshot.py" --url <url> --out-dir <run-dir>/pages/<連番> --authz-evidence <authz-dir>/authz.json --request-budget <authz-dir>/budget.json [--discover-urls --no-assets --discovered-urls-out <run-dir>/discovered-urls.json] [--coverage-manifest-in <run-dir>/crawl-resume-state.json [--continue-run --scope-manifest-in <run-dir>/scope-manifest.json]] --coverage-manifest-out <run-dir>/crawl-resume-state.json` (out-dir 直下の ledger と snapshot-index は呼ぶたびに書かれるので連番で分ける)
- 対象システムの公開 URL。対象 origin への通信は C12 の robots 事前確認と C09 (静的 HTTP snapshot) だけで行い、C15 は C09 の HTML をオフラインで再描画する。WebFetch は使わない (WebFetch は request ledger に計上されず最小間隔も掛からないので、C08 が run 中の WebFetch を origin に関わらず遮断する)。

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- C12 が `deny`/`unknown` を返したら停止し、2.5 の退避で `.esb-authz` を退避してから理由を提示する。budget 超過・429/403/robots-deny は停止条件として扱い部分取得のまま fact を確定しない。
- 最大反復回数: 5。

### 4.2 観測 / ロギング
- request ledger に request 数・byte・pages・再読込を計上する (C09 は呼びごとの `pages/<連番>/request-ledger.json` で、`--continue-run` の呼びは直前の段の試行と消費を引き継ぐ。run をまたぐ累計は `crawl-resume-state.json`。C15 は通信しないので request を数えず、`<run-dir>/request-ledger.json` の `browser_render[]` に試みを失敗も含めて 1 件ずつ足す)。stdout に取得件数・coverage サマリ。

### 4.3 セキュリティ
- AuthzEvidence の TTL 内のみ有効。認証後情報・機微は取得段で持ち出さない (redact は R3 の C11 が担保)。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 決定論 script (authz/fetch) 主体。対象への通信は C12 の robots 事前確認と静的 HTTP (C09 fetch-snapshot.py) に集約し、WebFetch は使わない。C15 は鍵画面ごとにその取得結果をオフラインで再描画する。browser-render は MCP 非依存でローカル headless Chrome を Bash 経由 CLI 起動して JS 実行後 DOM + screenshot を取り、描けないとき (ブラウザの不在・起動失敗・timeout は `cause` 付きの browser-unavailable、照合できる snapshot が無いときは snapshot-unavailable) は exit 3 を返す。C1 はその結果を `render/<screen_id>/render-result.json` に残し、C03 がその画面の rendered 観測だけを observation_gap にする (静的観測は続行)。

### 5.2 ゴール定義
- 目的: 認可された範囲内で、全 in-scope 画面の観測入力 (静的 HTTP snapshot + discovery) を低負荷で揃える。
- 背景: 認可外取得や過負荷は倫理・法務リスクと後段判定の腐敗を招く。budget と fail-closed hook で機構的に抑止する。
- 達成ゴール: C12 allow のもと、全 in-scope 画面の静的 HTTP snapshot と site coverage manifest が budget 内で取得され、fact が provenance 付きで書き出された状態。

### 5.3 完了チェックリスト (ゴール到達の停止条件)
- [ ] C12 が `allow` を返し AuthzEvidence/request budget/crawl_profile を発行した
- [ ] C09 discovery → C12 scope 分類で in_scope/excluded(+reason) 台帳を作った
- [ ] 全 in-scope 画面の静的 HTTP snapshot を budget 内で取得した (並列 1・budget 超過 0)
- [ ] 鍵画面を選び、screen_id の一覧を `site_inventory.key_screens` の値として記録した
- [ ] discovery 後の取得は、C12 の `--reuse-evidence` で分類し、最初の authz/budget と `crawl-resume-state.json` を `--continue-run --scope-manifest-in` 付きで C09 へ渡した
- [ ] 鍵画面で browser-render (C15) による rendered DOM/screenshot 取得を試み、各画面の結果を `--result-out` で `render/<screen_id>/render-result.json` に残した (exit 3 では止めずに続け、C03 がその画面を返却された reason の gap にする)
- [ ] `--resume` 時は前 run の `crawl-resume-state.json` を `--coverage-manifest-in` へ、前 run の scope manifest を `--discovered-urls` へ再投入し、bootstrap に `--start-run` を付けた
- [ ] 認可外 URL・認証必須領域へフェッチしていない

### 5.4 実行方式
- 固定手順を持たない。未充足項目を特定→手順を都度立案 (authz 実行 / budget 調整 / discovery 追加 / observation 起動)→実行→チェックリストで自己評価→全項目充足まで反復する (上限: Layer 4 最大反復回数)。

## Layer 6: オーケストレーション層 (ゴールシーク制御)

### 6.1 上位 skill との接続
- 呼び出し元: `run-extract-blueprint` SKILL の R1-fetch 局面。
- 後続 phase: R2-analyze が観測 fact を入力に分析へ進む。

### 6.2 ハンドオフ / 並列性
- 提供元: ユーザー (url/crawl_mode)・対象システム (HTTP)。
- 受領先: R2 (analyzer 群)。
- 引き渡し形式: snapshot fact records (成果物ディレクトリ配下の JSON) + `crawl-resume-state.json` + scope manifest + request ledger + 鍵画面の screen_id 一覧。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- 画面に取得件数・in_scope/excluded 件数・budget 消費サマリ (Markdown)。

### 7.2 言語
- 本文: 日本語 (CLI 引数 / JSON キー / enum は原文)。

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

`authz-classify.py` で AuthzEvidence/request budget/crawl_profile を確定し (`unknown` は deny)、allow のときだけ `fetch-snapshot.py` で全 in-scope 画面の静的 HTTP snapshot + URL discovery を取る (C09 静的 HTTP snapshot。WebFetch は使わない)。Layer 2.2 と 2.5 の取得状態を使って認可、発見、分類、取得を順に実行する。鍵画面では加えて browser-render で rendered DOM/screenshot 取得を試み、結果を `--result-out` に残す (MCP 非依存の headless Chrome を Bash 経由 CLI 起動。exit 1 は認可外で取得をやめ、exit 3 は止めずに次の鍵画面へ進む):
`python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/browser-render.py" --url <url> --out-dir <run-dir>/render/<screen_id> --authz-evidence <authz-dir>/authz.json --request-budget <authz-dir>/budget.json --snapshot-index <その URL を取った C09 の out-dir>/snapshot-index.json --screenshot --request-ledger <run-dir>/request-ledger.json --result-out <run-dir>/render/<screen_id>/render-result.json`
C15 の再描画は取得済み HTML をオフラインで開く。外部資源に依存する表示や挙動は欠測として記録する。evidence/budget を `<authz-dir>` (`${CLAUDE_PROJECT_DIR:-$PWD}/.esb-authz`) へ置き、全 fetch (browser-render の Bash 起動を含む) を C08 の fail-closed 境界内で走らせる。Layer 5 の完了チェックリストを唯一の停止条件とし、未充足項目を特定→解消手順を都度立案→実行→自己評価→全項目充足まで反復する (固定手順なし、上限: Layer 4 最大反復回数)。対象 origin 並列 1・budget・Retry-After・停止条件を緩めない。出力は件数・coverage サマリのみ、前置き禁止。
