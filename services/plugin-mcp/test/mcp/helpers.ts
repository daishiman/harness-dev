// MCP の試験の共通部品。handler を直接呼び、RS (token の検証) を通った後の ctx を作る。
import type { OAuthResourceContext } from "@cloudflare/workers-oauth-provider";
import { CLIENT_CAPABILITIES_META_KEY, PROTOCOL_VERSION_META_KEY } from "@modelcontextprotocol/server";
import { env } from "cloudflare:workers";
import type { AppEnv, GrantProps } from "../../src/env.ts";
import { mcpResourceHandler } from "../../src/mcp/handler.ts";

export const ORIGIN = "http://localhost:5173";
export const MODERN = "2026-07-28";
export const LEGACY = "2025-11-25";

export function mcpUrl(slug: string): string {
  return `${ORIGIN}/${slug}/mcp`;
}

/** 呼ばれた key を記録する回数制限の偽物。 */
export function fakeLimiter(success = true) {
  const keys: string[] = [];
  const limiter = {
    async limit({ key }: { key: string }) {
      keys.push(key);
      return { success };
    },
  } as RateLimit;
  return { keys, limiter };
}

export function testEnv(over: Partial<AppEnv> = {}): AppEnv {
  const base = env as unknown as AppEnv;
  return {
    DB: base.DB,
    OAUTH_KV: base.OAUTH_KV,
    ASSETS: base.ASSETS,
    PUBLIC_ORIGIN: ORIGIN,
    ALLOW_PASSWORD_LOGIN: "true",
    BETTER_AUTH_SECRET: base.BETTER_AUTH_SECRET,
    CONTINUATION_SECRET: base.CONTINUATION_SECRET,
    MCP_RATE_LIMITER: fakeLimiter().limiter,
    ...over,
  };
}

export function resourceCtx(props: GrantProps, scope: string[] = ["mcp"]): OAuthResourceContext<GrantProps> {
  return {
    props,
    auth: {
      token: "secret-token-value",
      audience: mcpUrl(props.plugin),
      scope,
      userId: props.userId,
      clientId: "client-test",
      expiresAt: Math.floor(Date.now() / 1000) + 3600,
    },
    waitUntil() {},
    passThroughOnException() {},
  } as unknown as OAuthResourceContext<GrantProps>;
}

let nextId = 1;

type Params = Record<string, unknown>;

const ACCEPT = "application/json, text/event-stream";

/** 2025 年版 (legacy) の要求。stateless なので initialize を挟まずに送れる。 */
export function legacyRequest(slug: string, method: string, params?: Params, headers: Record<string, string> = {}) {
  const id = nextId++;
  const body = { jsonrpc: "2.0", id, method, ...(params ? { params } : {}) };
  return new Request(mcpUrl(slug), {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: ACCEPT, "MCP-Protocol-Version": LEGACY, ...headers },
    body: JSON.stringify(body),
  });
}

/** Mcp-Name に載せる params の項目 (SDK の MCP_NAME_HEADER_SOURCE と同じ)。 */
const NAME_FIELD: Record<string, string> = { "tools/call": "name", "prompts/get": "name", "resources/read": "uri" };

/** Mcp-Name の値。ASCII 以外を含むときは Base64 の印付きにする。 */
function nameHeader(value: string): string {
  return /^[\x20-\x7e]*$/.test(value)
    ? value
    : `=?base64?${btoa(String.fromCharCode(...new TextEncoder().encode(value)))}?=`;
}

/** 2026-07-28 版 (modern) の要求。本文の _meta と header の両方に版を載せる。 */
export function modernRequest(slug: string, method: string, params: Params = {}, headers: Record<string, string> = {}) {
  const id = nextId++;
  const meta = { [PROTOCOL_VERSION_META_KEY]: MODERN, [CLIENT_CAPABILITIES_META_KEY]: {} };
  const body = { jsonrpc: "2.0", id, method, params: { ...params, _meta: meta } };
  const field = NAME_FIELD[method];
  const name = field !== undefined ? params[field] : undefined;
  return new Request(mcpUrl(slug), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: ACCEPT,
      "MCP-Protocol-Version": MODERN,
      "Mcp-Method": method,
      ...(typeof name === "string" ? { "Mcp-Name": nameHeader(name) } : {}),
      ...headers,
    },
    body: JSON.stringify(body),
  });
}

export interface RpcResponse {
  status: number;
  headers: Headers;
  body: {
    jsonrpc?: string;
    id?: unknown;
    result?: Record<string, unknown> & { _meta?: Record<string, unknown> };
    error?: { code: number; message: string; data?: unknown };
  } & Record<string, unknown>;
}

/** JSON でも SSE でも、最後の JSON-RPC の応答を取り出す。 */
export async function readRpc(res: Response): Promise<RpcResponse> {
  const text = await res.text();
  const type = res.headers.get("content-type") ?? "";
  let body: RpcResponse["body"] = {};
  if (type.includes("text/event-stream")) {
    const datas = text
      .split("\n")
      .filter((l) => l.startsWith("data:"))
      .map((l) => l.slice(5).trim())
      .filter((l) => l !== "");
    const last = datas.at(-1);
    if (last) body = JSON.parse(last);
  } else if (text !== "") {
    body = JSON.parse(text);
  }
  return { status: res.status, headers: res.headers, body };
}

export async function call(request: Request, props: GrantProps, e: AppEnv = testEnv(), scope?: string[]) {
  return mcpResourceHandler.fetch(request, e, resourceCtx(props, scope));
}

export async function rpc(request: Request, props: GrantProps, e: AppEnv = testEnv()): Promise<RpcResponse> {
  return readRpc(await call(request, props, e));
}

/** 試験用の利用者・プラグイン・grant を入れる (何度呼んでもよい)。 */
export async function seedAccess(db: D1Database, rows: {
  users: { id: string; status?: "active" | "suspended" }[];
  plugins: { slug: string; published: 0 | 1 }[];
  grants: { userId: string; slug: string }[];
}) {
  const now = Date.now();
  const stmts: D1PreparedStatement[] = [];
  for (const u of rows.users) {
    stmts.push(
      db
        .prepare("INSERT OR IGNORE INTO users (id, email, status, role, created_at) VALUES (?1, ?2, ?3, 'member', ?4)")
        .bind(u.id, `${u.id}@example.test`, u.status ?? "active", now),
    );
  }
  for (const p of rows.plugins) {
    stmts.push(
      db
        .prepare("INSERT OR IGNORE INTO plugins (id, slug, published, updated_at) VALUES (?1, ?2, ?3, ?4)")
        .bind(`p-${p.slug}`, p.slug, p.published, now),
    );
  }
  for (const g of rows.grants) {
    stmts.push(
      db
        .prepare("INSERT OR IGNORE INTO grants (user_id, plugin_id, granted_by, created_at) VALUES (?1, ?2, NULL, ?3)")
        .bind(g.userId, `p-${g.slug}`, now),
    );
  }
  await db.batch(stmts);
}

export async function auditCount(db: D1Database): Promise<number> {
  const row = await db.prepare("SELECT COUNT(*) AS n FROM audit_log").first<{ n: number }>();
  return row?.n ?? 0;
}

export async function lastAudit(db: D1Database) {
  return db
    .prepare("SELECT event, user_id, plugin_id, method, allowed, reason, corr FROM audit_log ORDER BY id DESC LIMIT 1")
    .first<{
      event: string;
      user_id: string | null;
      plugin_id: string | null;
      method: string | null;
      allowed: number;
      reason: string | null;
      corr: string | null;
    }>();
}

/** tools/call の結果の本文 (text を全部つないだもの)。 */
export function toolText(r: RpcResponse): string {
  const content = (r.body.result?.content ?? []) as { type: string; text?: string }[];
  return content.map((c) => c.text ?? "").join("");
}
