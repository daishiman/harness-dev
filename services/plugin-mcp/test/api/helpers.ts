// 管理 API の試験の共通部品。Hono の app を直接呼び、cookie は自前の Jar で持ち回る。
import { createExecutionContext, waitOnExecutionContext } from "cloudflare:test";
import { secretFromUri, totpFromBase32 } from "../../seed/otp.ts";
import { api } from "../../src/api/app.ts";
import { createAuth } from "../../src/auth/auth.ts";
import { type AppEnv, originOf } from "../../src/env.ts";

/** Set-Cookie を覚えて、次の要求の Cookie に載せる。 */
export class Jar {
  private readonly map = new Map<string, string>();

  store(res: Response): void {
    for (const line of res.headers.getSetCookie()) {
      const [pair = "", ...attrs] = line.split(";");
      const eq = pair.indexOf("=");
      if (eq < 0) continue;
      const name = pair.slice(0, eq).trim();
      const value = pair.slice(eq + 1).trim();
      const expired =
        value === "" ||
        attrs.some((a) => /^\s*max-age\s*=\s*(0|-\d+)\s*$/i.test(a)) ||
        attrs.some((a) => {
          const m = /^\s*expires\s*=\s*(.+)$/i.exec(a);
          return m !== null && Date.parse(m[1]!) <= Date.now();
        });
      if (expired) this.map.delete(name);
      else this.map.set(name, value);
    }
  }

  header(): string {
    return [...this.map].map(([k, v]) => `${k}=${v}`).join("; ");
  }

  names(): string[] {
    return [...this.map.keys()];
  }

  clone(): Jar {
    const j = new Jar();
    for (const [k, v] of this.map) j.map.set(k, v);
    return j;
  }
}

export interface Client {
  env: AppEnv;
  jar: Jar;
}

export function client(env: AppEnv): Client {
  return { env, jar: new Jar() };
}

export interface SendOptions {
  /** null で Origin を付けない。既定は env の origin。 */
  origin?: string | null;
  /** null で Content-Type を付けない。既定は application/json (GET 以外)。 */
  contentType?: string | null;
  /** JSON にせずそのまま送る本文。 */
  raw?: string;
}

/** /api/* に要求を送り、Set-Cookie を jar に入れる。 */
export async function send(
  cl: Client,
  method: string,
  path: string,
  body?: unknown,
  opts: SendOptions = {},
): Promise<Response> {
  const origin = originOf(cl.env);
  const h = new Headers();
  const cookie = cl.jar.header();
  if (cookie) h.set("Cookie", cookie);
  const hasBody = method !== "GET" && method !== "HEAD";
  if (hasBody) {
    const o = opts.origin === undefined ? origin : opts.origin;
    if (o !== null) h.set("Origin", o);
    const t = opts.contentType === undefined ? "application/json" : opts.contentType;
    if (t !== null) h.set("Content-Type", t);
  }
  const payload = hasBody ? (opts.raw ?? JSON.stringify(body ?? {})) : undefined;
  const req = new Request(`${origin}${path}`, { method, headers: h, ...(payload !== undefined ? { body: payload } : {}) });
  const ctx = createExecutionContext();
  const res = await api.fetch(req, cl.env, ctx);
  await waitOnExecutionContext(ctx);
  cl.jar.store(res);
  return res;
}

export async function json<T = Record<string, unknown>>(res: Response): Promise<T> {
  return (await res.json()) as T;
}

export interface SeededUser {
  appUserId: string;
  authUserId: string | null;
  email: string;
  password: string;
}

let seq = 0;

/** 試験ごとに重ならない email。 */
export function uniqueEmail(tag: string): string {
  seq += 1;
  return `${tag}-${Date.now().toString(36)}-${seq}@example.test`;
}

/**
 * 許可リスト (users) と、Better Auth の user・account (password) を入れる。
 * signedUp=false なら許可リストだけ (まだ一度もログインしていない人)。
 */
export async function seedUser(
  env: AppEnv,
  o: { email?: string; role?: "admin" | "member"; status?: "active" | "suspended"; password?: string; signedUp?: boolean } = {},
): Promise<SeededUser> {
  const email = o.email ?? uniqueEmail(o.role ?? "member");
  const password = o.password ?? "test-password-0001";
  const appUserId = `u-${crypto.randomUUID().slice(0, 12)}`;
  await env.DB.prepare("INSERT INTO users (id, email, status, role, created_at) VALUES (?1, ?2, 'active', ?3, ?4)")
    .bind(appUserId, email.toLowerCase(), o.role ?? "member", Date.now())
    .run();
  let authUserId: string | null = null;
  if (o.signedUp !== false) {
    const ctx = await createAuth(env).$context;
    const user = await ctx.internalAdapter.createUser({ email, name: email, emailVerified: true }, { method: "admin" });
    if (!user) throw new Error("seedUser: createUser が拒否された");
    await ctx.internalAdapter.linkAccount({
      userId: user.id,
      providerId: "credential",
      accountId: user.id,
      password: await ctx.password.hash(password),
    });
    authUserId = user.id;
  }
  if (o.status === "suspended") {
    await env.DB.prepare("UPDATE users SET status = 'suspended' WHERE id = ?1").bind(appUserId).run();
  }
  return { appUserId, authUserId, email, password };
}

export async function signInPassword(cl: Client, email: string, password: string): Promise<Response> {
  return send(cl, "POST", "/api/auth/sign-in/email", { email, password });
}

/** いまの session で TOTP を登録し、確認まで済ませる。返すのは認証アプリに入れる base32 の secret。 */
export async function enrollTotp(cl: Client, password?: string): Promise<string> {
  const res = await send(cl, "POST", "/api/auth/two-factor/enable", password === undefined ? {} : { password });
  if (res.status !== 200) throw new Error(`two-factor/enable: ${res.status} ${await res.text()}`);
  const body = await json<{ totpURI?: string; backupCodes?: unknown }>(res);
  if (!body.totpURI) throw new Error("totpURI がない");
  const secret = secretFromUri(body.totpURI);
  const v = await send(cl, "POST", "/api/auth/two-factor/verify-totp", { code: await totpFromBase32(secret) });
  if (v.status !== 200) throw new Error(`verify-totp: ${v.status} ${await v.text()}`);
  return secret;
}

export async function verifyTotp(cl: Client, secret: string): Promise<Response> {
  return send(cl, "POST", "/api/auth/two-factor/verify-totp", { code: await totpFromBase32(secret) });
}

/** password でログインし、TOTP を登録して MFA を通した client (管理者・利用者のどちらにも使う)。 */
export async function mfaClient(
  env: AppEnv,
  o: { role?: "admin" | "member"; email?: string } = {},
): Promise<{ cl: Client; user: SeededUser; secret: string }> {
  const user = await seedUser(env, { role: o.role ?? "member", ...(o.email ? { email: o.email } : {}) });
  const cl = client(env);
  const r = await signInPassword(cl, user.email, user.password);
  if (r.status !== 200) throw new Error(`sign-in: ${r.status} ${await r.text()}`);
  const secret = await enrollTotp(cl, user.password);
  return { cl, user, secret };
}
