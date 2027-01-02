// Better Auth の設定。Worker (D1) とスキーマ生成・seed (node:sqlite) の両方から使う。
// 環境に依存する値は AuthDeps で受け取り、ここでは D1 や env を直接読まない。
import type { BetterAuthOptions } from "better-auth";
import { APIError, createAuthMiddleware, getSessionFromCtx } from "better-auth/api";
import { twoFactor } from "better-auth/plugins/two-factor";
import { PASSWORD_MAX, PASSWORD_MIN } from "./password-policy.ts";
import { AUTH_BASE_PATH } from "./routes.ts";

export const SESSION_TTL_SECONDS = 7 * 24 * 60 * 60;

export interface AuthDeps {
  database: BetterAuthOptions["database"];
  secret: string;
  baseURL: string;
  /** ローカルだけ email + password を有効にする。本番は false。 */
  allowPassword: boolean;
  google?: { clientId: string; clientSecret: string } | undefined;
  /** 許可リスト (E7) に載り、status=active か。 */
  isAllowed: (email: string) => Promise<boolean>;
  /** TOTP を通った session に印を付ける。 */
  markMfa: (sessionToken: string, at: number) => Promise<void>;
}

export function authOptions(d: AuthDeps) {
  return {
    appName: "Plugin MCP",
    baseURL: d.baseURL,
    basePath: AUTH_BASE_PATH,
    secret: d.secret,
    database: d.database,
    // CSRF: Origin がこの一覧に無い状態変更の要求を拒否する (T7)。
    trustedOrigins: [d.baseURL],
    // 利用者は管理者が許可リストに入れる。自分で登録する経路は作らない。
    emailAndPassword: {
      enabled: d.allowPassword,
      disableSignUp: true,
      minPasswordLength: PASSWORD_MIN,
      maxPasswordLength: PASSWORD_MAX,
    },
    // HTTP から呼べる経路は src/auth/routes.ts の一覧 (allowlist) だけで、src/api/app.ts の入口が残りを 404 にする。
    // 例えばパスワードの変更は、確認コード (mfa) の検査と監査を通す自前の経路 (POST /api/me/password) だけにする。
    // Better Auth の /change-password は session さえあれば通る (確認コードの前の session でも) ので、一覧に入れない。
    // 入口で止めるのは HTTP だけで、server 側の auth.api.changePassword は通る (src/api/account.ts が使う)。
    // disabledPaths は使わない (一覧を 2 つ持たない。引数を持つ経路を塞げない理由は routes.ts)。
    socialProviders: d.google
      ? {
          google: {
            clientId: d.google.clientId,
            clientSecret: d.google.clientSecret,
            prompt: "select_account" as const,
          },
        }
      : {},
    session: {
      expiresIn: SESSION_TTL_SECONDS,
      updateAge: 24 * 60 * 60,
      // 停止・削除などで session を消したら次の要求から効かせるため、session は毎回 D1 から読む (cookie に写さない)。
      cookieCache: { enabled: false },
      additionalFields: {
        mfaVerifiedAt: { type: "number", required: false, input: false },
      },
    },
    // ローカルと試験では連続ログインを止めないよう無効にする。
    // verify-totp は session がある経路 (Google ログイン後) だと Better Auth の試行回数の制限が効かない。
    // 5 分に 5 回までにして総当たりを止める (6 桁を当てるには平均で約 230 日かかる)。
    rateLimit: {
      enabled: !d.allowPassword,
      storage: "database" as const,
      customRules: { "/two-factor/verify-totp": { window: 300, max: 5 } },
    },
    advanced: {
      ipAddress: { ipAddressHeaders: ["cf-connecting-ip"] },
      // 実行時の schema 検査を切る。有効だと isolate ごとに最初の認証の要求が D1 を introspect して待つ
      // (往復が増え、CPU も Free の上限を超える)。migration と schema が合うことは、
      // test/api/auth-cost.test.ts が同じ設定のまま explicitSchemaCheck で確かめる。
      database: { validateSchema: false },
    },
    plugins: [
      twoFactor({
        issuer: "Plugin MCP",
        // Google ログインの人 (password を持たない) も TOTP を登録できるようにする。
        allowPasswordless: true,
        skipVerificationOnEnable: false,
      }),
    ],
    databaseHooks: {
      user: {
        create: {
          before: async (user) => {
            // hd は使わず、Google が確かめた email と許可リストで判定する。
            if (!user.emailVerified || !(await d.isAllowed(user.email))) return false;
            return { data: user };
          },
        },
      },
      session: {
        create: {
          before: async (session, ctx) => {
            const found = await ctx?.context.internalAdapter.findUserById(session.userId);
            if (!found || !(await d.isAllowed(found.email))) return false;
            return { data: session };
          },
        },
      },
    },
    hooks: {
      after: createAuthMiddleware(async (ctx) => {
        if (ctx.path === "/two-factor/enable") {
          // backup code は出さない (TOTP を失くしたら管理者が登録をやり直す)。
          const returned = ctx.context.returned as { totpURI?: string } | undefined;
          if (returned && !(returned instanceof Error) && returned.totpURI) {
            return ctx.json({ totpURI: returned.totpURI });
          }
          return;
        }
        if (ctx.path !== "/two-factor/verify-totp") return;
        if (ctx.context.returned instanceof APIError) return;
        const s = ctx.context.newSession ?? ctx.context.session ?? (await getSessionFromCtx(ctx));
        if (s?.session?.token) await d.markMfa(s.session.token, Date.now());
      }),
    },
  } satisfies BetterAuthOptions;
}
