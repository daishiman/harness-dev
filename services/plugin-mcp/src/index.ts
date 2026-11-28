// Worker の入口 (T01)。経路ごとに受け持ちへ渡すだけで、判断はそれぞれの module が持つ。
//
//   /api, /api/*                                   管理 UI と利用者の API (Hono。Better Auth を含む)
//   /authorize                                     認可の画面と決定 (ログインと 3 点確認のあと grant を作る)
//   /.well-known/oauth-protected-resource/<slug>/mcp  プラグインごとの PRM (RFC 9728)
//   /<slug>/mcp (とその配下)                         プラグインごとの MCP (token の確かめは RS、中身は mcp/handler)
//   /_runtime/<slug>/<sha256>.tar.gz              runtime pack の download (prepare_runtime の短い期限の token。runtime/route.ts)
//   /register                                      client の登録 (1 日の上限つき。oauth/register.ts)
//   /.well-known/* の残り, /oauth/*                AS (metadata・token・revocation)
//   それ以外                                       静的な SPA (assets。知らない path は index.html)
//
// assets.run_worker_first (wrangler.jsonc) に上の経路を並べてあるので、SPA の配信がこれらを横取りしない。
import { api } from "./api/app.ts";
import { SLUG_PATTERN } from "./api/slug.ts";
import { onScheduled } from "./cron/daily.ts";
import { type AppEnv, weakSecrets } from "./env.ts";
import { handleAuthorize } from "./oauth/authorize.ts";
import { handleRegister } from "./oauth/register.ts";
import { oauthFor } from "./oauth/server.ts";
import { RUNTIME_PREFIX, handleRuntime } from "./runtime/route.ts";

/** `/<slug>/mcp` とその配下。slug の形の正本は src/api/slug.ts。 */
const MCP_PATH = new RegExp(`^/(${SLUG_PATTERN})/mcp(?:/.*)?$`);
const PRM_PREFIX = "/.well-known/oauth-protected-resource";

function notFound(): Response {
  return new Response(null, { status: 404, headers: { "Cache-Control": "no-store" } });
}

export default {
  async fetch(request, env, ctx): Promise<Response> {
    const path = new URL(request.url).pathname;

    // secret が無い・短い・ライブラリの既定値のままなら、どの経路も動かさない (静的な画面は assets が配る)。
    const weak = weakSecrets(env);
    if (weak.length > 0) {
      // 値は出さず、足りない secret の名前だけを残す (wrangler tail で見える)。
      console.error(`署名の鍵が足りません: ${weak.join(", ")}`);
      return new Response("サービスの設定が終わっていないため、いまは使えません。", {
        status: 503,
        headers: { "Cache-Control": "no-store", "Content-Type": "text/plain; charset=utf-8" },
      });
    }

    if (path === "/api" || path.startsWith("/api/")) return api.fetch(request, env, ctx);
    if (path === "/authorize") return handleAuthorize(request, env);
    // pack は static assets にもあるが、assets から直に配ると権限の確認と監査を通らない。必ずここを通す。
    if (path.startsWith(RUNTIME_PREFIX)) return handleRuntime(request, env);

    const oauth = oauthFor(env);

    if (path.startsWith(`${PRM_PREFIX}/`)) {
      // PRM は canonical resource の path だけ (別名は返さない。RFC 9728 §3.3)。配下の path は RS が 404 にする。
      const m = MCP_PATH.exec(path.slice(PRM_PREFIX.length));
      const rs = m ? oauth.rs(m[1]!) : null;
      return rs ? rs.fetch(request, env, ctx) : notFound();
    }

    const mcp = MCP_PATH.exec(path);
    if (mcp) {
      // 一覧に無い slug は 401 の challenge ではなく 404 (無い資源の認可を client に始めさせない)。
      // slug の一覧は公開の marketplace と同じなので、404 と 401 の違いで新しく知られることは無い。
      const rs = oauth.rs(mcp[1]!);
      return rs ? rs.fetch(request, env, ctx) : notFound();
    }

    if (path === "/register") return handleRegister(request, env, ctx, oauth.as);
    if (path.startsWith("/.well-known/") || path.startsWith("/oauth/")) return oauth.as.fetch(request, env, ctx);

    return env.ASSETS.fetch(request);
  },

  async scheduled(controller, env): Promise<void> {
    await onScheduled(controller, env);
  },
} satisfies ExportedHandler<AppEnv>;
