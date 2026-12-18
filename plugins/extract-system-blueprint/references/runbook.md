# 運用 runbook

extract-system-blueprint の **導入 (install / setup) と実行 (run)** の運用手順。

> 本 plugin は**参考/学習目的限定**。認証必須領域への無断到達・実侵入・認可外スクレイピングは行わない
> (C12 が allow した AuthzEvidence 範囲外は C08 hook が fail-closed 遮断する)。

## 1. install

marketplace 配布 plugin (`distributable: true`)。導入経路は 3 つ。

| 経路 | 手順 |
|---|---|
| marketplace | プラグインマーケットプレイスから `extract-system-blueprint` を追加する |
| CLI | `claude plugin` で marketplace 追加後に本 plugin を install する |
| Desktop | Desktop アプリのプラグイン設定から `extract-system-blueprint` を有効化する |

install 後の起動名は通常 `/extract-system-blueprint:extract-blueprint` (ローカル開発時は `/extract-blueprint`)。

## 2. setup

外部サービス連携・MCP server・API トークンは**不要**。観測は **stdlib Python (`html.parser` + `urllib`、
外部ライブラリ導入なし)** による**静的 DOM/HTML/CSS 解析を常時 baseline** とし、任意の headless Chrome 経路
(2.3) の rendered fact を上乗せする**両方併用**で行う (どちらもローカル完結・外部公開なし)。成果物はローカル
のみへ生成する。

成果物生成の C11 は Python 3.10 以上を使い、同じ Python を隔離モード (`-I`) で起動して正本スキーマを検査する。
`python3 -I -c 'import jsonschema'` が失敗する場合は、`jsonschema` を仮想環境に導入する。

```bash
python3 -I -m venv .venv-esb
source .venv-esb/bin/activate
python3 -I -m pip install jsonschema
python3 -I -c 'import jsonschema'
```

確認後、その仮想環境の `python3` が選ばれる状態でプラグインを起動する。隔離モードではユーザー領域に導入したパッケージや
`PYTHONPATH` は読み込まれない。依存を読み込めない場合、スキーマ検査は終了コード 2 を返し、C11 は生成結果を失敗として報告する。

### 2.1 静的観測 (stdlib)

C09 (`fetch-snapshot.py`) が低負荷取得した保存済み HTML と linked CSS から `static-observation.json` を
emit する。新規 connector ファイルや外部 runtime は使わない。含む内容:

- 要素ツリー / 見出し階層 (h1-h6) / nav・link 構造 / form (action・method・field)
- meta・OGP・JSON-LD / 宣言色 (CSS 由来) / font トークン (font-family・src・weight) / a11y semantic
  (role・aria・alt・label)

C03 (`frontend-surface-analyzer`) はこの `static-observation.json` を provenance 付き fact 化する。

- network 統制の**実効層は C08 hook (PreToolUse exit2)** であり、`.claude-plugin/plugin.json` の
  `permissions.network` は宣言層 (意図の表明) — 実行時遮断は hook が担う。
- 全取得は C08 の fail-closed 境界 (認可 + 残予算検査) 内で走る。

### 2.2 レンダリング必須観測の欠測扱い (unconfigured_consequence・正本)

以下は stdlib の静的解析では取得できないため、**捏造せず** `observation_gap` として記録する
(fact/inference へ昇格させない):

- 実ピクセル描画 / JS 実行後 DOM / interaction 後の状態
- computed 幾何 (`bounding_box_px`) / hover・focus・active 等の動的 state
- CWV (LCP/CLS/INP/TTFB) 実測値

記録形式は `observation_gap` (`observation_status: blocked`, reason=`static-analysis-only`)。JS 実行を要する
観測が当該対象の重要 fact (受入 C1/C9 必須 fact) に該当する場合でも、静的解析限界による gap は正直に記録する
(無言欠落は不可)。gap として記録せず無言で欠落させた場合は C9/C02 が FAIL にし、gap として正直に記録されて
いれば静的解析限界は減点対象とせず C02 が draft の品質を判定する。

> **任意の headless Chrome 経路がある場合** (下記 2.3): JS 実行後 DOM・screenshot 等の一部はブラウザ経路で
> fact 化できる。ブラウザで取れない環境 (バイナリ不在・起動失敗・timeout) では C15 が exit 3 と `cause` を返し、
> C03 はその画面の観測を reason=`browser-unavailable` (`cause` を添える) として記録する (静的経路の gap は従来どおり
> reason=`static-analysis-only`)。

### 2.3 ブラウザ情報取得 (任意・headless Chrome CLI — MCP ではない)

JS 実行後 DOM・viewport screenshot・rendered/computed な視覚情報は、**ローカルにインストールされた
headless Chrome/Chromium を Bash 経由 subprocess で起動**する `scripts/browser-render.py` (R1 の C1 が鍵画面ごとに
呼ぶ CLI。C03 は C1 が残した `render/<screen_id>/render-result.json` を読むだけで、起動しない) で取得する。
本 plugin は **MCP サーバー接続を一切持たない** — ブラウザ取得は「Bash 経由 headless Chrome CLI」であって MCP ではない。静的観測 (2.1) の上に載る **progressive enhancement** で、あれば rendered fact が
増え、無ければ静的観測のみで続行する。

- **前提 (任意依存)**: ローカルに Chrome/Chromium バイナリ (`chromium` / `google-chrome` 等)。バイナリは
  `--browser-bin <path>` または env `ESB_BROWSER_BIN` で明示でき (優先度は `--browser-bin` > env > PATH 探索)、
  未指定時は PATH 上の `chromium` / `google-chrome` 等を探索する。
- **認可・二重 fail-closed**: URL を含む Bash 呼びは C08 fetch-authz hook が捕捉し、browser-render 自身も
  C12 (`authz-classify.py`) の `decide()` を import 共有して二重に fail-closed する (判定ロジックは重複実装
  しない)。低負荷レバー (対象 origin 並列 **1**・最小間隔 **2000ms**・`timeout`・`Retry-After` 尊重) は
  静的観測と共通で不変で、数えるのは C12 の robots preflight と C09 の request である。C15 は C09 の snapshot-index で
  HTML を digest 照合し、全 host の名前解決 (`--host-resolver-rules`) と proxy (`--proxy-server` を到達しない loopback へ)
  を塞いだ `file://` で開くので、対象 origin にも第三者 origin にも通信せず、request budget も使わない。外部 CSS・
  JavaScript・API は再生しないので、それに依存する観測は理由付きで欠測にする (reason=`external-assets-not-replayed`)。
  remote font 由来の headless ハングは `--disable-remote-fonts --virtual-time-budget` で回避する。request ledger の
  `browser_render[]` には認可と引数検査を通過した試み (exit 0/3) を 1 回ごとに 1 件追記する。
  exit 1/2 は台帳に追記しない。
- **出力**: `rendered/<host>-<url-digest>.rendered.html` (JS 実行後 DOM) と `rendered/<host>-<url-digest>.screenshot.png`
  (viewport screenshot、`--screenshot` 指定時)。引数のパース後は `--result-out` に `{url, exit_code, result, error}` を
  書く (`result` は stdout の JSON で exit 1/2 では null、`error` は stderr の文で exit 0/3 では null)。

起動例:

```
python3 -I "$CLAUDE_PLUGIN_ROOT/scripts/browser-render.py" \
  --url <url> \
  --out-dir <run-dir>/render/<screen_id> \
  --authz-evidence <authz-dir>/authz.json \
  --request-budget <authz-dir>/budget.json \
  --snapshot-index <その URL を取った C09 の out-dir>/snapshot-index.json \
  --screenshot \
  --request-ledger <run-dir>/request-ledger.json \
  --result-out <run-dir>/render/<screen_id>/render-result.json
```

exit コード:

| exit | 意味 | 後段 (R1 の C1 / C03) の扱い |
|---|---|---|
| `0` | 取得成功 (rendered DOM、`--screenshot` 指定時は screenshot も。screenshot だけ失敗したときは `screenshot_path` が null で `notes` に理由) | C03 が rendered fact として記録し、screenshot は C11 が draft 内へ写して annotated SVG の下敷きにする (screenshot だけ失敗なら screenshot を gap にし、その画面を `site_inventory.render_gaps` に reason=`screenshot-failed` で載せる) |
| `1` | 認可外 (C12 が allow 以外)。描画しない | fail-closed。C1 は取得をやめ、`.esb-authz` を退避して報告し、run を終える (R2 へ進まない。次の run は `--resume`)。R2 に届いた場合だけ C03 は rendered 観測を blocked gap (reason に `error` の文) とし、`render_gaps` には載せない |
| `2` | usage エラー (必須引数不足・設定不備など) | 呼び出し側を修正 |
| `3` | 再描画できない。`browser-unavailable` なら `cause` は `binary-not-found` (バイナリ解決不能)・`launch-failed` (dump-dom の起動失敗・非 0 終了)・`timeout`、`notes` に理由。照合できる snapshot が無い (200 で切り詰めの無い行が 1 件に決まらない・digest 不一致) ときは reason=`snapshot-unavailable` で `cause` は null | **graceful 縮退**。C1 は止めずに次の鍵画面へ進む。C03 は `observation_gap` (blocked) を記録し、静的 HTTP (C09 `urllib` snapshot) 観測のみで続行する。`browser-unavailable` (`cause` を添える) の画面は `site_inventory.render_gaps` に載せ、`snapshot-unavailable` は載せない (鍵画面の gap として残る) |

## 3. run

```
/extract-blueprint <url> [--crawl-mode single|full_site] [--resume]
```

- 提示されたローカル draft を `accept-as-is` で受け取ると完了する。`diagnose` を選んだ場合だけ C02 に進む。起動順は `/extract-blueprint` の「順序保証」を参照する。
- C08 hook の bootstrap は**単一 Python 呼び** (`python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/authz-classify.py" --url <url> --evidence-out <dir>/authz.json --budget-out <dir>/budget.json`) が正本 (`authz-classify.py` 自身が出力親dirを作る。C01 の allowed-tools は `Bash(python3 *)` のみで compound Bash は許可されない)。hook は呼び時点で dir 不在なら非アクティブで素通し、呼び完了時には dir+evidence が揃って以後の全 tool call が enforce される (evidence 不在窓なし)。**`mkdir` 単独先行は禁止**: dir 発見で hook が即アクティブ化し、C12 呼び自身が evidence 不在=fail-closed deny で遮断される (bootstrap deadlock)。`ESB_RUN=1` は hook が別プロセスで spawn されるため Bash セッション内 export では継承されず、セッション起動時 env としてのみ有効な補助上書き。

### 3.1 crawl mode と全域被覆

| mode | 挙動 |
|---|---|
| `single` (既定) | 入口周辺のみ観測する |
| `full_site` | 全 in-scope URL を被覆する (per-run 有界 + multi-run resume で全 URL へ到達) |

- **scope 分類 (C12 が SSOT)**: C09 が discovery した URL 群を、system 関連 (same-origin + 明示承認 related
  origin) = `in_scope`、アフィリエイト/広告/外部 SNS/トラッカー/utm 付き外部リンク = `excluded` (reason 付き) に
  **fail-closed 分類**する (判定不能は `excluded`)。
- **multi-run resume**: full_site は 1 run で全部取り切らず、per-run 有界予算内で観測し、未到達 URL を C09 の
  `crawl-resume-state.json` の `pending` に残す。再開 run は `--resume` で前 run の同じ状態を写し、C12 の
  `--start-run --coverage-manifest-in` へ、前 run の scope manifest を `--discovered-urls` へ渡して、`covered` に無い
  in_scope と `pending` を分類対象へ再投入し、C09 の `--coverage-manifest-in` にも同じ状態を渡す (writer=C09、C12 は
  `--start-run` の `run_start_ledger` と自分の robots preflight の計上だけ / reader=C12・C09。C11 の
  `site-coverage-manifest.json` は request ledger を持たないので渡さない)。同一 run の discovery 後は C12 の分類結果と
  `--continue-run` を指定して残りの予算で取得する。既消費の budget もこの file で引き継ぐ (手順は C01 の
  `skills/run-extract-blueprint/prompts/R1-fetch.md` の 2.5)。
- **瞬間負荷レバーは両モード不変**: 対象 origin 並列 **1**・最小間隔 **2000ms**・`Retry-After` 尊重・有界
  backoff・停止条件 (429/403/robots-deny/budget-exhausted/unstable-response) を single/full_site で緩めない。
  per-run 既定予算の**引き上げはユーザー承認対象**。

## 4. 観測カバレッジ (visual formation field 一覧)

C03 は主要画面ごとに、以下の **visual formation カテゴリ**を provenance 付き fact として採取する
(未取得 field は欠落させず `not_observed` + reason)。

| カテゴリ | 主な内容 |
|---|---|
| `identity` | element_id / parent_id / locator / tag / role / accessible_name |
| `geometry` | bounding_box (px / normalized) / intrinsic_size / box model (margin/border/padding) |
| `layout` | display / position / z_index / stacking_context / flex / grid / gap / overflow / sticky-fixed |
| `paint` | 前景/背景色 / gradient / border / radius / shadow / opacity / filter / caret/accent/selection/scrollbar 色 / 色値の正準表現 (hex8 + gamut) |
| `typography` | font_family / fallbacks / font_source (provider/src) / size / weight / line_height / letter_spacing |
| `media` | asset_type / src(hash) / srcset / object_fit / svg_viewbox / icon_label |
| `effects` | transform / clip_path / mask |
| `pseudo_elements` | before / after / marker / placeholder / selection |
| `state` | default / hover / focus / active / disabled / checked / validation / cursor |
| `motion` | transition / animation / keyframe_summary / prefers_reduced_motion |
| `responsive` | viewport_profile / breakpoint or container change / profile 差分 |
| `a11y` | semantic_role / focus_order / hit_target_size / contrast_ratio |
| `tokens` | css_custom_properties / resolved_design_tokens |

> **静的 baseline の限界と browser-render 補完**: 上表のうちレンダリング/JS 実行/computed style を要する
> field (`geometry` の `bounding_box (px)`・`state` の hover/focus/active・`motion` の実 animation・実ピクセル
> 描画) は stdlib 静的経路では取得できないが、**任意の headless Chrome 経路 (2.3) が使える環境では
> browser-render が rendered fact 化する**。再描画できない場合は `observation_gap` (`observation_status: blocked`,
> reason=`browser-unavailable` か `snapshot-unavailable`、外部資源に依存する観測は `external-assets-not-replayed`。純静的 baseline のみの gap は reason=`static-analysis-only`) として記録する。
> CWV は field/RUM 計測必須でいずれの経路でも取得できず gap のまま残す。宣言由来で取れる field
> (tag/role/accessible_name・宣言色・font トークン・宣言 layout プロパティ・a11y semantic 等) は静的
> baseline で fact として採取する。

- **coverage manifest**: 画面 → region → 主要 element の階層で **対象数 / 抽出数 / not_observed 数**を示し網羅率を追跡する。
- **gap の扱い**: budget 枯渇・429/403・robots-deny・レンダリング必須 field の静的解析限界・canvas/WebGL/closed
  shadow DOM は **無言欠落させず** `not_observed` / `observation_gap` / `site_inventory.pending` に理由付きで
  記録する。観測済み鍵画面の無言欠落は C9 FAIL。

## 5. 参考/学習目的限定

- 本 plugin は参考システムの**公開情報の低負荷観測**に限る。認証必須領域・認可外 origin へアクセスしない。
- 生成物 (各正本) には**参考/学習目的限定**の注記を焼く。
- security 推測は**受動観測のみ** (侵入テスト/脆弱性スキャン/認証突破は行わない。C04 / OWASP レンズの guard)。

## 関連

- 原則レンズ: [`expert-lens-roster.md`](expert-lens-roster.md)
- 認可 preflight / scope 分類: `$CLAUDE_PLUGIN_ROOT/scripts/authz-classify.py`
- 取得 / URL discovery / 静的観測 emit: `$CLAUDE_PLUGIN_ROOT/scripts/fetch-snapshot.py`
- ブラウザ情報取得 (任意・headless Chrome CLI): `$CLAUDE_PLUGIN_ROOT/scripts/browser-render.py`
- fail-closed 境界 (fetch-authz): `$CLAUDE_PLUGIN_ROOT/hooks/pre-fetch-authz-guard.py`
