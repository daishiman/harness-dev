// Worker の binding と変数。wrangler.jsonc と .dev.vars (ローカル) / wrangler secret (本番) から入る。
// Secret の値はログ・応答・監査ログに出さない。

export interface AppEnv {
  DB: D1Database;
  /** OAuth の grant・token・client (workers-oauth-provider が使う)。権限の正本にはしない。 */
  OAUTH_KV: KVNamespace;
  ASSETS: Fetcher;
  /** 利用者の内部 ID ごとの MCP 呼び出しの制限 (200回/60秒。wrangler.jsonc)。 */
  MCP_RATE_LIMITER: RateLimit;
  PUBLIC_ORIGIN: string;
  /** "true" のときだけ email + password のログインを有効にする (ローカル専用)。 */
  ALLOW_PASSWORD_LOGIN: string;
  BETTER_AUTH_SECRET: string;
  /** continuation token の HMAC 鍵。 */
  CONTINUATION_SECRET: string;
  GOOGLE_CLIENT_ID?: string;
  GOOGLE_CLIENT_SECRET?: string;
  /** vitest だけが入れる (applyD1Migrations 用。形は cloudflare:test の D1Migration と同じ)。 */
  TEST_MIGRATIONS?: { name: string; queries: string[] }[];
}

/** OAuth の grant に入れて、token ごとに暗号化して持つ値。 */
export interface GrantProps {
  /** users.id (内部 ID)。email は入れない。 */
  userId: string;
  /** 認可したプラグインの slug。resource (audience) と同じ単位。 */
  plugin: string;
}

export function originOf(env: AppEnv): string {
  return env.PUBLIC_ORIGIN.replace(/\/+$/, "");
}

/** 署名の鍵の最小の長さ (文字)。scripts/setup-dev-vars.ts は 32 bytes の乱数 (base64url で 43 文字) を作る。 */
export const MIN_SECRET_LENGTH = 32;
/** better-auth 1.7 が secret の無いときに代わりに使う既定値。39 文字あるので、長さだけでは弾けない。 */
const BETTER_AUTH_FALLBACK_SECRET = "better-auth-secret-12345678901234567890";
const SIGNING_SECRETS = ["BETTER_AUTH_SECRET", "CONTINUATION_SECRET"] as const;

/**
 * 署名の鍵が足りない secret の名前 (値は返さない)。空の配列なら揃っている。
 * secret を入れ忘れた Worker が、誰でも知っている鍵で session・同意の取引・token に署名しないように、入口で止める。
 */
export function weakSecrets(env: Pick<AppEnv, (typeof SIGNING_SECRETS)[number]>): string[] {
  return SIGNING_SECRETS.filter((key) => {
    const value: unknown = env[key];
    return typeof value !== "string" || value.length < MIN_SECRET_LENGTH || value === BETTER_AUTH_FALLBACK_SECRET;
  });
}

/**
 * email + password のログインを許すか。ALLOW_PASSWORD_LOGIN="true" に加えて、公開 origin が
 * loopback (localhost / 127.0.0.1) のときだけ真にする。本番で変数を誤って "true" にしても効かない。
 */
export function passwordLoginAllowed(env: AppEnv): boolean {
  if (env.ALLOW_PASSWORD_LOGIN !== "true") return false;
  try {
    const host = new URL(originOf(env)).hostname;
    return host === "localhost" || host === "127.0.0.1";
  } catch {
    return false;
  }
}
