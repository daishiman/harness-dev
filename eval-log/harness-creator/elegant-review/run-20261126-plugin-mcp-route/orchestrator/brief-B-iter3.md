# 反復 3 wave 2: 担当 B (画面) への追加の指示

共通の指示は `<run>/orchestrator/brief-exec.md`。先にそれを読む。

## 担当の指摘 (`<run>/findings.json` で 1 件ずつ読む)

F-1306・F-1305・F-0319・F-0016 (画面の側)・F-0304 (画面の側)・F-0620 (web/api.ts の写し)・F-0622 (web 側)・F-0311・F-0006 (web 側)

## 書いてよい範囲 (write_scope)

- `services/plugin-mcp/web/` (kit の CSS `catalog-default.css`・`hiraga-color-system.css` は除く。上書きは `web/index.css`)
- `services/plugin-mcp/test/web/`
- **wave 1 の担当 A から移した分**: `services/plugin-mcp/src/api/admin.ts` と `services/plugin-mcp/test/api/admin.test.ts`。
  管理の API の応答に、目録の `skippedPlugins` を足すためだけに使う。ほかの直しはしない。

`src/mcp/`・`src/catalog.ts`・`src/route-table.ts`・`src/runtime/` は読むだけ (wave 1 で確定した約束)。直したくなったら報告の needs_from_others に書く。

## wave 1 で確定した約束 (読んで使う。形は変えない)

1. `src/mcp/prep-text.ts` の `PREP_TEXT` (import の無い pure な module。web/components/local-runtime.tsx が既に import している)
   - `revokeConnection`: 接続の取消の効き方 (MCP は止まる。受け取った download の URL は期限 10 分まで使える)
   - `revokePermission`: 権限の取消の効き方 (MCP も download も止まる)
   - `revoke`: 上の 2 つをつないだ文 (末尾は「。」)
   - `cleanup`: 取り消した後も手元に残るもの (pack・入れた hook・agent) と片付け方
2. `src/route-table.ts` の `ROUTE_TABLE`・`ROUTE_ROW` (import の無い pure な module)。種類ごとの `adminLabel`・`userLabel`・`g4Label`・`via`・`inBody`・`inPack`・`keptAfterRevoke`。種類の名前は `src/catalog.ts` の `EXCLUDED_KINDS` と同じ。
3. `src/catalog.ts` の `Catalog.skippedPlugins: {slug, reason}[]` (経路から外したプラグイン)。`src/api/plugin-spec.ts` の `excluded[]` は `{kind, via, files, reasons[]}` になった。
4. `src/api/slug.ts` の `SLUG_PATTERN`・`SLUG_RE` (pure。web/logic.ts が既に import している)。

## wave 1 の担当から B への頼みごと (行番号は今のコードで確かめ直す)

担当 A から:
- `web/components/local-runtime.tsx:179` 付近で、文の後ろに「。」を足していて「。。」になる (PREP_TEXT.revoke は「。」で終わる)。
- `web/components/local-runtime.tsx:10`・`:115` と `web/screens/Guide.tsx:191` の「10 分」を手で書かない。PREP_TEXT の文を使う。どうしても数を出すなら、test/web の試験で `src/runtime/token.ts` の `RUNTIME_TOKEN_TTL_MS` と照らす (画面の bundle に token.ts を import しない)。
- `web/screens/Guide.tsx:202` → `PREP_TEXT.revokeConnection` を使う。
- `AccessSheet.tsx:374`・`MyPlugins.tsx:56`・`PluginGuide.tsx:87-88`・`PluginsHome.tsx:743-746` の取消の文 → `PREP_TEXT.revokePermission` と `PREP_TEXT.cleanup` を使う。
- 接続の画面 (`connections.tsx:3`・`:17`・`:22` 付近) の取消の文 → `PREP_TEXT.revokeConnection` を使う。
- web の中の slug の型・長さの上限は `SLUG_PATTERN`・`SLUG_RE` (と、あれば名前の上限の定数) から引く。web に別の正規表現を書かない。

担当 C から:
- `web/format.ts` の `EXCLUDED_LABELS` (と `VIA_LABELS` があればそれも) を `ROUTE_ROW[kind].adminLabel` (または userLabel) から引く。画面に出る語が変わるなら、その画面の試験を直す。
- 管理画面のプラグイン一覧の末尾に「MCP に載せていないプラグイン」として `skippedPlugins` (slug と reason) を出す。0 件なら節ごと出さない。管理の API (`src/api/admin.ts` の一覧の関数) の応答に `skippedPlugins` を足し、`web/api.ts` の型も合わせる。
- `PluginsHome.tsx` の「配らないもの」に、`excluded[].reasons` を出す。

## 画面の直し (UD-2・UD-6)

- F-0319: ヘッダーは左から「ナビの開閉・サービス名 (member は「Plugin MCP」、admin は「Plugin MCP 管理」)・アカウントのメニュー」。member に「管理」の語を見せない。
- F-1305: ナビと題とメニューで同じ画面を同じ名前で呼ぶ。アカウントの設定のページの先頭に、6 節の見出しへ飛ぶ目次を置く。
- F-1306: `web/index.css` の効かない宣言 (後ろの節が上書きしているもの) を 1 か所にまとめる。kit の CSS は変えない。

## 型の写し (F-0311・F-0622 (1)・F-0006 (1)・F-0620)

- `web/api.ts` の型のうち、`src/catalog.ts`・`src/api/plugin-spec.ts`・`src/api/*.ts` に正本があるものは `import type` で引く (既に `../src/catalog.ts` から import type している)。`import type` は bundle に実装を持ち込まない。
- 正本の側が Worker の実装 (D1・KV・SDK) を import している file から `import type` するのはよい。値 (`const`) を import するのは pure な module (prep-text.ts・route-table.ts・slug.ts・catalog.ts の定数のうち import の無いもの) に限る。値の import が要るのに正本が pure でなければ、報告に書く。
- `web/api.ts` の LocalRuntimeSpec などの写しを、正本からの `import type` に置き換える。

## 試験

- 試験は `test/web/` に書く。直した文と表の値を照らす試験を足す (例: 画面の取消の文が PREP_TEXT の値と同じ、EXCLUDED_LABELS が ROUTE_ROW と同じ、skippedPlugins が管理画面に出る)。
- pnpm は動かせない。import と型は周りのコードを読んで確かめる。orchestrator が後で typecheck・vitest・build をまとめて流す。

## 返す形

`brief-exec.md` の JSON (lane は "B")。
