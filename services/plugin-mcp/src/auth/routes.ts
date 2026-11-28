// Better Auth の経路のうち、HTTP (/api/auth/*) から呼べるものの一覧 (allowlist)。説明の正本は docs/personal-data.md の 2。
//
// 一覧に無い要求は、src/api/app.ts の入口が Better Auth に渡さずに 404 にする (無い経路と同じ応答にし、在るかどうかを見分けさせない)。
//   - allowlist にする理由: Better Auth の版や plugin が経路を足しても、ここに書き足すまで HTTP からは呼べない (fail-closed)。
//     Better Auth には、本人の名前・メール・ログインの方法・session を変える経路 (/update-user・/change-email・/delete-user・
//     /link-social・/unlink-account・/revoke-sessions など) がある。どれも自前の経路の検査 (確認コード) と監査を通らない。
//   - Better Auth の disabledPaths は使わない。正規化した path の完全一致でしか比べないので、引数を持つ経路
//     (/reset-password/:token など) を塞げない。また Better Auth の中で止めると、塞いだ経路でも rate limit の行を D1 に書く。
//   - 比べるのは method と、要求の path そのもの (decode も末尾の / の除去もしない)。1 字でも違えば通さない。
//   - server 側の auth.api.* (getViewer の getSession、src/api/account.ts の changePassword など) は HTTP を通らないので、この一覧に関係なく使える。
//     MCP の OAuth (/authorize) も getViewer だけを使い、ここには来ない。

/** Better Auth の basePath。src/auth/options.ts の basePath と入口の門が同じ値を使う。 */
export const AUTH_BASE_PATH = "/api/auth";

/** "METHOD /path" (basePath より後) → 使う場所。ここに無い経路は HTTP から 404。 */
export const AUTH_HTTP_ROUTES = {
  "POST /sign-in/email": "ログイン画面の password (ローカルだけ。本番は emailAndPassword が無効なので Better Auth が断る)",
  "POST /sign-in/social": "Google ログインの始まり (web/screens/Login.tsx)",
  "GET /callback/google": "Google から戻る先 (redirect_uri)",
  "GET /error": "Google から戻ったときに state が読めないと、Better Auth がブラウザを送る先 (errorCallbackURL を読む前の失敗)",
  "GET /get-session": "画面の最初の判定 (許可リストの判定より手前で、session があるか)",
  "POST /sign-out": "ログアウト",
  "POST /two-factor/enable": "確認コードの登録",
  "POST /two-factor/disable": "確認コードの登録し直し (最初の段)",
  "POST /two-factor/verify-totp": "確認コードの確認 (通ると session に mfa の印が付く)",
} as const satisfies Record<string, string>;

const ALLOWED: ReadonlySet<string> = new Set(Object.keys(AUTH_HTTP_ROUTES));

/** Better Auth に渡してよい要求か。pathname は URL の path そのもの (例: /api/auth/get-session)。 */
export function isAuthRouteAllowed(method: string, pathname: string): boolean {
  if (!pathname.startsWith(`${AUTH_BASE_PATH}/`)) return false;
  return ALLOWED.has(`${method} ${pathname.slice(AUTH_BASE_PATH.length)}`);
}
