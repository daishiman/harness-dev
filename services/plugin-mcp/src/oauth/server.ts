// OAuth 2.1 の認可サーバ (1つ) と、プラグインごとの保護リソース (T04)。
//
// - token の audience (resource) は `${origin}/<slug>/mcp`。別のプラグイン用の token は RS が 401 で断る。
// - 認可のときに grant の props へ {userId, plugin} を入れ、token の発行・更新のたびに
//   tokenExchangeCallback で 3 点 (E6・E10・E8) を D1 の 1 文で確かめる。
// - 拒否なら invalid_grant を投げる。ライブラリがその grant と token を全部消す。
//   D1 の一時的な失敗は temporarily_unavailable にして grant は残す (障害で全員が再認可にならないように)。
import {
  OAuthAuthorizationServer,
  OAuthError,
  OAuthResourceServer,
  type TokenExchangeCallbackOptions,
} from "@cloudflare/workers-oauth-provider";
import catalog from "../../build/bundles/catalog.js";
import { checkAndAudit, denyMessage } from "../domain/check-and-audit.ts";
import { type AppEnv, type GrantProps, originOf } from "../env.ts";
import { mcpResourceHandler } from "../mcp/handler.ts";

export const ACCESS_TOKEN_TTL = 7 * 24 * 60 * 60;
export const REFRESH_TOKEN_IDLE_TTL = 30 * 24 * 60 * 60;
export const SCOPE = "mcp";

const SLUGS = new Set(catalog.plugins.map((p) => p.slug));

export function resourceUrl(origin: string, slug: string): string {
  return `${origin}/${slug}/mcp`;
}

/** resource (`${origin}/<slug>/mcp`) から slug を取り出す。一覧に無ければ null。 */
export function slugOfResource(origin: string, resource: string | undefined): string | null {
  if (!resource) return null;
  const prefix = `${origin}/`;
  if (!resource.startsWith(prefix) || !resource.endsWith("/mcp")) return null;
  const slug = resource.slice(prefix.length, -"/mcp".length);
  return SLUGS.has(slug) ? slug : null;
}

export function isGrantProps(v: unknown): v is GrantProps {
  return (
    typeof v === "object" &&
    v !== null &&
    typeof (v as GrantProps).userId === "string" &&
    typeof (v as GrantProps).plugin === "string"
  );
}

export interface OAuthSet {
  origin: string;
  as: OAuthAuthorizationServer<AppEnv>;
  /** slug の RS。一覧に無い slug は null。 */
  rs(slug: string): OAuthResourceServer<AppEnv, GrantProps> | null;
}

function build(origin: string): OAuthSet {
  const as = new OAuthAuthorizationServer<AppEnv>({
    issuer: origin,
    resources: [...SLUGS].map((s) => resourceUrl(origin, s)),
    authorizeEndpoint: `${origin}/authorize`,
    tokenEndpoint: `${origin}/oauth/token`,
    clientRegistrationEndpoint: `${origin}/register`,
    accessTokenTTL: ACCESS_TOKEN_TTL,
    refreshTokenIdleTTL: REFRESH_TOKEN_IDLE_TTL,
    scopesSupported: [SCOPE],
    // CIMD (client の metadata を外から取ってくる) は使わない。外向きの fetch と KV の書込みを増やさない。
    clientIdMetadataDocumentEnabled: false,
    // 登録した client に期限を付けない (undefined を明示する。省くと既定の 90 日になる)。
    // 期限があると、残りが半分を切った client は token の応答のあとで登録を延ばす KV の書込みが起き、
    // これは監査ログに残らないので 1 日の見積り (Cron の kv_writes_est) から漏れる。
    // client の record は「どの client か」を表すだけで、使えるかどうかは毎回 D1 の 3 点確認で決まるので、
    // 期限が無くても権限の取消は遅れない。record の数は /register の 1 日の上限 (oauth/register.ts) で抑える。
    clientRegistrationTTL: undefined,
    tokenExchangeCallback: (o) => onTokenExchange(origin, o),
  });

  const rsCache = new Map<string, OAuthResourceServer<AppEnv, GrantProps>>();
  return {
    origin,
    as,
    rs(slug) {
      if (!SLUGS.has(slug)) return null;
      let rs = rsCache.get(slug);
      if (!rs) {
        const plugin = catalog.plugins.find((p) => p.slug === slug)!;
        rs = new OAuthResourceServer<AppEnv, GrantProps>({
          resourceMetadata: {
            resource: resourceUrl(origin, slug),
            authorization_servers: [origin],
            resource_name: plugin.name,
          },
          requiredScopes: [SCOPE],
          handler: mcpResourceHandler,
          validateToken: (env) => (resource, token) => as.validateToken<GrantProps>(resource, token, env),
        });
        rsCache.set(slug, rs);
      }
      return rs;
    },
  };
}

export async function onTokenExchange(origin: string, o: TokenExchangeCallbackOptions<AppEnv>): Promise<void> {
  const props: unknown = o.props;
  // props のプラグインと token の audience が食い違う grant は使えない (作り直しても直らないので消す)。
  if (!isGrantProps(props) || resourceUrl(origin, props.plugin) !== o.resource) {
    throw new OAuthError("invalid_grant", { description: "この認可は別のプラグイン用です。" });
  }
  const r = await checkAndAudit(o.env.DB, {
    userId: props.userId,
    plugin: props.plugin,
    event: "token",
    method: o.grantType,
    at: Date.now(),
  });
  if (r.allowed) return;
  if (r.reason === "error") {
    throw new OAuthError("temporarily_unavailable", {
      description: denyMessage(r.reason),
      statusCode: 503,
      headers: { "Retry-After": "30" },
    });
  }
  throw new OAuthError("invalid_grant", { description: denyMessage(r.reason) });
}

const cache = new Map<string, OAuthSet>();

/** origin ごとに 1 つ作って使い回す (isolate の中で)。 */
export function oauthFor(env: AppEnv): OAuthSet {
  const origin = originOf(env);
  let set = cache.get(origin);
  if (!set) {
    set = build(origin);
    cache.set(origin, set);
  }
  return set;
}
