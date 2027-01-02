// プラグインの slug の形の正本。目録の slug・MCP の URL (/<slug>/mcp)・runtime pack の URL と同じ文字だけを通す。
// import の無い pure な module なので、画面 (web/logic.ts) からも読める (Worker の部品を画面の bundle に入れない)。
/** slug の文字の並び (先頭と末尾の印なし)。URL の path の正規表現 (src/index.ts・src/runtime/route.ts) はこれを埋め込む。 */
export const SLUG_PATTERN = "[a-z0-9][a-z0-9-]{0,63}";
export const SLUG_RE = new RegExp(`^${SLUG_PATTERN}$`);
