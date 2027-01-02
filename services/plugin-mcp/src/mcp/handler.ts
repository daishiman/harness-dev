// MCP の入口 (T06)。OAuth の RS が token を確かめた後に呼ばれ、要求ごとに次の順で処理する。
//
//   path → scope → Origin → HTTP method → Content-Type → 本文の大きさ → JSON → 形 (batch・通知・応答)
//   → props とプラグインの照合 → 回数の制限 (D1 より前) → 3 点確認と監査 (D1 の 1 文) → SDK
//
// - 権限は毎回 D1 で確かめる (権限の取消は次の呼び出しから効く)。isolate には判定結果を残さない。
//   runtime pack の download (src/runtime/route.ts) も同じ確認を通る。接続の取消は、この前の OAuth の RS が断る。
// - 通知 (id の無い JSON-RPC) は 202 で受け流し、D1 にも SDK にも触れない (応答も副作用も無いので)。
// - 拒否は HTTP 200 の in-band で返す。tools/call は isError の結果 (model が理由を読める)、
//   それ以外は JSON-RPC error。HTTP の 4xx を使うのは、回数の制限 (429) と要求の形の誤りだけ。
// - token の値はどこにも出さない (SDK に渡す authInfo.token も伏せ字)。
import { type OAuthResourceContext, insufficientScope } from "@cloudflare/workers-oauth-provider";
import {
  type AuthInfo,
  type JSONRPCRequest,
  type McpHttpHandler,
  SERVER_INFO_META_KEY,
  createMcpHandler,
  isJSONRPCNotification,
  isJSONRPCRequest,
  isJsonContentType,
  isLegacyRequest,
  originValidationResponse,
} from "@modelcontextprotocol/server";
import catalog from "../../build/bundles/catalog.js";
import { loaders } from "../../build/bundles/loaders.js";
import { SLUG_PATTERN } from "../api/slug.ts";
import type { CatalogPlugin } from "../catalog.ts";
import { checkAndAudit, denyMessage } from "../domain/check-and-audit.ts";
import { sha256Hex } from "../domain/hmac.ts";
import { withinRateLimit } from "../domain/rate-limit.ts";
import { type AppEnv, type GrantProps, originOf } from "../env.ts";
import type { LoadBundle } from "./compose.ts";
import { type ServerDeps, createPluginServer } from "./server.ts";

/** oauth/server.ts の SCOPE と同じ値 (import すると循環するので持ち直す。等しいことは試験で確かめる)。 */
export const MCP_SCOPE = "mcp";
/** 要求の本文の上限。run_script の入力の上限 (約 13 万字・UTF-8 で最大 4 bytes/字) に余裕を持たせた値。 */
export const MAX_BODY_BYTES = 1024 * 1024;
/** 権限が無いときの JSON-RPC error の code (実装定義の範囲 -32000〜-32099 から、MCP が使っていない番号)。 */
export const DENIED_CODE = -32003;
/** 回数の制限で断るときの code。 */
export const RATE_LIMITED_CODE = -32000;
export const RATE_LIMIT_RETRY_AFTER_SEC = 60;

/** `/<slug>/mcp`。slug の形の正本は src/api/slug.ts の SLUG_PATTERN (src/index.ts・src/runtime/route.ts と同じ)。 */
export const MCP_PATH_RE = new RegExp(`^/(${SLUG_PATTERN})/mcp$`);
const TOOL_NAME_RE = /^[a-z_]{1,40}$/;
const METHOD_RE = /^[A-Za-z0-9_/.:-]{1,64}$/;

const PLUGINS = new Map(catalog.plugins.map((p) => [p.slug, p]));

const loadBundle: LoadBundle = async (key) => {
  const load = loaders[key];
  if (!load) throw new Error("bundle not found");
  return (await load()).default;
};

// ---- 応答の組み立て ----

type JsonRpcId = string | number | null;

function json(body: unknown, status = 200, headers: Record<string, string> = {}): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store", ...headers },
  });
}

function rpcError(id: JsonRpcId, code: number, message: string, status = 200, headers?: Record<string, string>) {
  return json({ jsonrpc: "2.0", id, error: { code, message } }, status, headers);
}

function serverInfo(plugin: CatalogPlugin) {
  return { name: `plugin-mcp-${plugin.slug}`, title: plugin.name, version: plugin.version };
}

/**
 * tools/call の拒否。modern (2026-07-28) の client は resultType の無い結果を捨てるので、
 * SDK の encode と同じ印 (resultType と _meta の serverInfo) を付ける。tools/call は cache の対象外なので ttlMs は付けない。
 */
function deniedToolResult(id: JsonRpcId, plugin: CatalogPlugin, message: string, modern: boolean): Response {
  const result: Record<string, unknown> = { content: [{ type: "text", text: message }], isError: true };
  if (modern) {
    result.resultType = "complete";
    result._meta = { [SERVER_INFO_META_KEY]: serverInfo(plugin) };
  }
  return json({ jsonrpc: "2.0", id, result });
}

// ---- 本文 ----

/** 上限を超えたら読むのをやめて null。Content-Length が無い (chunked) 要求も同じ上限で止める。 */
async function readBodyCapped(request: Request, max: number): Promise<Uint8Array | null> {
  if (!request.body) return new Uint8Array();
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > max) {
      await reader.cancel().catch(() => {});
      return null;
    }
    chunks.push(value);
  }
  const out = new Uint8Array(size);
  let at = 0;
  for (const c of chunks) {
    out.set(c, at);
    at += c.byteLength;
  }
  return out;
}

const utf8 = new TextDecoder("utf-8", { fatal: true, ignoreBOM: false });

// ---- 監査に残す値 ----

/** 監査の method。tools/call は tool 名まで残す。client が送る文字列なので、形が想定外なら "?" にする。 */
export function auditMethod(req: JSONRPCRequest): string {
  if (req.method === "tools/call") {
    const name = (req.params as { name?: unknown } | undefined)?.name;
    return `tools/call:${typeof name === "string" && TOOL_NAME_RE.test(name) ? name : "?"}`;
  }
  return METHOD_RE.test(req.method) ? req.method : "?";
}

/** run_script の continuation があれば、その hash の先頭を相関 id にする (token そのものは残さない)。 */
async function auditCorr(req: JSONRPCRequest): Promise<string | undefined> {
  if (req.method !== "tools/call") return undefined;
  const args = (req.params as { arguments?: unknown } | undefined)?.arguments;
  const cont = typeof args === "object" && args !== null ? (args as { continuation?: unknown }).continuation : undefined;
  return typeof cont === "string" && cont.length > 0 ? (await sha256Hex(cont)).slice(0, 16) : undefined;
}

// ---- SDK ----

interface DepsCarrier {
  deps: ServerDeps;
}

const sdkHandlers = new Map<string, McpHttpHandler>();

/** slug ごとに 1 つ。要求ごとの値 (利用者・時刻) は authInfo.extra で factory へ渡す。 */
function sdkHandler(plugin: CatalogPlugin): McpHttpHandler {
  let h = sdkHandlers.get(plugin.slug);
  if (!h) {
    h = createMcpHandler(
      ({ authInfo }) => {
        const deps = (authInfo?.extra as DepsCarrier | undefined)?.deps;
        if (!deps) throw new Error("missing request deps");
        return createPluginServer(plugin, deps);
      },
      {
        legacy: "stateless",
        // 途中の通知を出さないので、modern でも 1 つの JSON で返す (SSE に切り替えない)。
        responseMode: "json",
        keepAliveMs: 0,
        // 内容 (引数や本文) は出さず、種類だけを残す。
        onerror: (e) => console.error("mcp error", e.name),
      },
    );
    sdkHandlers.set(plugin.slug, h);
  }
  return h;
}

// ---- 入口 ----

export const mcpResourceHandler = {
  async fetch(request: Request, env: AppEnv, ctx: OAuthResourceContext<GrantProps>): Promise<Response> {
    const url = new URL(request.url);
    const m = MCP_PATH_RE.exec(url.pathname);
    const plugin = m ? PLUGINS.get(m[1]!) : undefined;
    if (!plugin) return json({ error: "not_found" }, 404);

    if (!ctx.auth.scope.includes(MCP_SCOPE)) {
      return insufficientScope(ctx.auth, [MCP_SCOPE], "この token には MCP を使う権限 (scope) がありません。");
    }

    // DNS rebinding 対策 (MCP の Streamable HTTP の MUST)。Origin が無い要求 (Claude Code・Codex) はそのまま通す。
    const badOrigin = originValidationResponse(request, [new URL(originOf(env)).hostname]);
    if (badOrigin) return badOrigin;

    if (request.method !== "POST") {
      // stateless なので GET (通知の stream) と DELETE (session の終了) は持たない。
      return json({ error: "method_not_allowed" }, 405, { Allow: "POST" });
    }
    if (!isJsonContentType(request.headers.get("content-type"))) {
      return rpcError(null, -32700, "Content-Type は application/json にしてください。", 415);
    }

    const declared = Number(request.headers.get("content-length") ?? "0");
    if (Number.isFinite(declared) && declared > MAX_BODY_BYTES) {
      return rpcError(null, -32600, "要求が大きすぎます。", 413);
    }
    const bytes = await readBodyCapped(request, MAX_BODY_BYTES);
    if (bytes === null) return rpcError(null, -32600, "要求が大きすぎます。", 413);

    let body: unknown;
    try {
      body = JSON.parse(utf8.decode(bytes));
    } catch {
      return rpcError(null, -32700, "JSON として読めませんでした。", 400);
    }
    if (Array.isArray(body)) {
      // batch は 2025-06-18 で仕様から外れた。1 要求 = 1 回の確認と監査に揃えるため受け付けない。
      return rpcError(null, -32600, "batch (配列) の要求は受け付けません。1 つずつ送ってください。", 400);
    }
    if (isJSONRPCNotification(body)) return new Response(null, { status: 202 });
    if (!isJSONRPCRequest(body)) {
      return rpcError(null, -32600, "JSON-RPC の要求の形ではありません。", 400);
    }
    const req = body;

    if (req.method === "subscriptions/listen") {
      // 一覧は変わらない (listChanged: false) ので、通知の stream は持たない。
      return rpcError(req.id, -32601, "subscriptions/listen には対応していません。", 200);
    }

    const props = ctx.props;
    if (props.plugin !== plugin.slug) {
      // RS が audience を確かめているので通常は起きない。props と path が食い違う token は使わせない。
      return rpcError(req.id, DENIED_CODE, denyMessage("no_grant"), 403);
    }

    if (!(await withinRateLimit(env.MCP_RATE_LIMITER, props.userId))) {
      return rpcError(req.id, RATE_LIMITED_CODE, denyMessage("rate_limited"), 429, {
        "Retry-After": String(RATE_LIMIT_RETRY_AFTER_SEC),
      });
    }

    const nowMs = Date.now();
    const check = await checkAndAudit(env.DB, {
      userId: props.userId,
      plugin: plugin.slug,
      event: "mcp",
      method: auditMethod(req),
      corr: await auditCorr(req),
      at: nowMs,
    });
    if (!check.allowed) {
      const message = denyMessage(check.reason);
      if (req.method === "tools/call") {
        const modern = !(await isLegacyRequest(request, body));
        return deniedToolResult(req.id, plugin, message, modern);
      }
      return rpcError(req.id, DENIED_CODE, message);
    }

    const deps: ServerDeps = {
      userId: props.userId,
      continuationSecret: env.CONTINUATION_SECRET,
      nowMs,
      load: loadBundle,
      origin: originOf(env),
    };
    const authInfo: AuthInfo = {
      token: "[redacted]",
      clientId: ctx.auth.clientId ?? "unknown",
      scopes: ctx.auth.scope,
      ...(ctx.auth.expiresAt !== undefined ? { expiresAt: ctx.auth.expiresAt } : {}),
      extra: { deps } satisfies DepsCarrier as unknown as Record<string, unknown>,
    };
    return sdkHandler(plugin).fetch(request, { authInfo, parsedBody: body });
  },
};
