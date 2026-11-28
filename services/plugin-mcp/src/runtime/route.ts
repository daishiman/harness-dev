// runtime pack の download: GET /_runtime/<slug>/<sha256>.tar.gz (prepare_runtime が出した短い期限の token で通す)。
//
// 判定の順 (前の段で断ったら、後の段には進まない):
//   1. GET 以外は 405。path の形が違えば 404。
//   2. Bearer の token を読む。署名・期限・path (slug と sha256) との一致のどれかが合わなければ 401。
//   3. 目録の今の版の pack でなければ 404 (古い版の token は、版を上げた後は使えない)。
//   4. 回数制限 (利用者ごと。MCP の呼び出しと同じ limiter を別の鍵で使う)。超えたら D1 に触れずに 429。
//   5. 3 点確認と監査 (checkAndAudit。event は runtime)。権限を取り消された人は、token の期限内でも 403。
//      接続 (KV の OAuth の grant) は見ない。token は接続の id を持たないので、接続を取り消しても、出した token は
//      期限まで通る (利用者に見せる文は src/mcp/prep-text.ts の PREP_TEXT.revokeConnection・revokePermission)。
//   6. static assets から pack を読んで返す。読めない・SPA の index.html が返ったときは 404。
//      assets 上の file 名は `.pack` (catalog.ts の runtimeAssetPath)。`.gz` で終わる名前だと、配る側が
//      Content-Encoding: gzip を付けて Worker の fetch が本文を展開し、bytes が目録の sha256 と合わなくなる。
//
// pack の中身は公開 repository と同じなので、この門は秘密を守るためではなく、権限の確認と監査のためにある。
// token は URL に載せない (Authorization header だけ)。log にも出さない。
import catalog from "../../build/bundles/catalog.js";
import { SLUG_PATTERN } from "../api/slug.ts";
import { type CatalogPlugin, runtimeAssetPath } from "../catalog.ts";
import { checkAndAudit, denyMessage } from "../domain/check-and-audit.ts";
import { sha256Hex } from "../domain/hmac.ts";
import { withinRateLimit } from "../domain/rate-limit.ts";
import type { AppEnv } from "../env.ts";
import { RATE_LIMIT_RETRY_AFTER_SEC } from "../mcp/handler.ts";
import { readRuntimeToken } from "./token.ts";

export const RUNTIME_PREFIX = "/_runtime/";
/**
 * `/_runtime/<slug>/<sha256>.tar.gz`。slug の形は src/api/slug.ts の SLUG_PATTERN が正本 (MCP の URL と同じ)、
 * sha256 は小文字の hex 64 字。RUNTIME_PREFIX は / と _ だけなので、そのまま正規表現に埋め込める。
 */
export const RUNTIME_PATH = new RegExp(`^${RUNTIME_PREFIX}(${SLUG_PATTERN})/([0-9a-f]{64})\\.tar\\.gz$`);
export const RUNTIME_AUDIT_METHOD = "runtime_download";

/** pack を読む先。既定は static assets (build/public/_runtime/ を vite が配る)。 */
export interface RuntimePackStore {
  /**
   * request は route が作り直したもの。URL の path は assets 上の名前 (`.pack`) に写してあり、
   * 元の要求の header (Authorization など) は持たない。
   */
  get(request: Request): Promise<Response>;
}

export interface RuntimeRouteDeps {
  nowMs?: number;
  store?: RuntimePackStore;
  plugins?: ReadonlyMap<string, CatalogPlugin>;
}

const PLUGINS: ReadonlyMap<string, CatalogPlugin> = new Map(catalog.plugins.map((p) => [p.slug, p]));

function assetsStore(env: AppEnv): RuntimePackStore {
  return {
    // Worker から ASSETS を呼ぶと run_worker_first を通らずに asset を直に読む。
    get: (request) => env.ASSETS.fetch(request),
  };
}

function text(status: number, body: string | null, headers: Record<string, string> = {}): Response {
  return new Response(body, {
    status,
    headers: {
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
      ...(body === null ? {} : { "Content-Type": "text/plain; charset=utf-8" }),
      ...headers,
    },
  });
}

const RETRY = "prepare_runtime をもう一度呼んで、新しい手順で用意し直してください。";

function unauthorized(): Response {
  return text(401, `download の許可が確かめられませんでした (期限切れか、別の pack の許可です)。${RETRY}`, {
    "WWW-Authenticate": 'Bearer error="invalid_token"',
  });
}

/** `Authorization: Bearer <token>` の token。scheme の大文字小文字は問わない。 */
function bearer(request: Request): string | null {
  const h = request.headers.get("Authorization");
  const m = h ? /^Bearer[ ]+(\S+)$/i.exec(h.trim()) : null;
  return m ? m[1]! : null;
}

export async function handleRuntime(request: Request, env: AppEnv, deps: RuntimeRouteDeps = {}): Promise<Response> {
  if (request.method !== "GET") return text(405, null, { Allow: "GET" });

  const path = new URL(request.url).pathname;
  const m = RUNTIME_PATH.exec(path);
  if (!m) return text(404, null);
  const slug = m[1]!;
  const sha256 = m[2]!;

  const token = bearer(request);
  const now = deps.nowMs ?? Date.now();
  const claim = token ? await readRuntimeToken(env.CONTINUATION_SECRET, token) : null;
  if (!token || !claim || claim.s !== slug || claim.h !== sha256 || claim.e <= now) return unauthorized();

  const plugin = (deps.plugins ?? PLUGINS).get(slug);
  if (!plugin?.runtime || plugin.runtime.path !== path) {
    return text(404, `この版の pack はもうありません (プラグインの版が上がった可能性があります)。${RETRY}`);
  }

  if (!(await withinRateLimit(env.MCP_RATE_LIMITER, `runtime:${claim.u}`))) {
    return text(429, denyMessage("rate_limited"), { "Retry-After": String(RATE_LIMIT_RETRY_AFTER_SEC) });
  }

  const check = await checkAndAudit(env.DB, {
    userId: claim.u,
    plugin: slug,
    event: "runtime",
    method: RUNTIME_AUDIT_METHOD,
    corr: (await sha256Hex(token)).slice(0, 16),
    at: now,
  });
  if (!check.allowed) return text(403, denyMessage(check.reason));

  let res: Response;
  try {
    // 元の要求の header (Authorization を含む) は渡さない。
    res = await (deps.store ?? assetsStore(env)).get(new Request(new URL(runtimeAssetPath(path), request.url)));
  } catch (e) {
    console.error("runtime pack read failed", e instanceof Error ? e.name : typeof e);
    return text(404, `pack を読めませんでした。${RETRY}`);
  }
  // not_found_handling が SPA なので、無い file には index.html (text/html) が返る。
  if (!res.ok || !res.body || (res.headers.get("Content-Type") ?? "").startsWith("text/html")) {
    console.error("runtime pack missing", res.status);
    await res.body?.cancel();
    return text(404, `pack を読めませんでした。${RETRY}`);
  }

  // Content-Length は写さない (Content-Encoding の扱いで本文の長さと食い違うと、download が途中で止まる)。
  // Range の要求にも 200 で全体を返す (assets がそうするので、そのまま)。
  return new Response(res.body, {
    status: 200,
    headers: {
      "Content-Type": "application/gzip",
      "Cache-Control": "private, no-store",
      "X-Content-Type-Options": "nosniff",
      "Content-Disposition": `attachment; filename="${slug}-${sha256.slice(0, 12)}.tar.gz"`,
    },
  });
}
