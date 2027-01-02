// /authorize の同意画面 (T04)。
//
// GET : 認可要求を検証 → ログイン (MFA 済み) を確かめる → 3 点確認 → 同意画面。
// POST: Origin・ログイン・署名付きの取引 (tx) を確かめる → 許可なら 3 点確認をもう一度通して grant を作る。
//
// 権限が無い人には同意画面を出さない (grant も token も作らない)。tx は「この画面をこの人に見せた」ことの
// 署名で、10 分で切れる。認可要求そのもの (query) は tx に入れて、POST で改めて検証し直す。
import {
  type AuthRequest,
  AuthorizationError,
  authorizationErrorRedirect,
} from "@cloudflare/workers-oauth-provider";
import catalog from "../../build/bundles/catalog.js";
import { type Viewer, getViewer } from "../auth/auth.ts";
import { checkAndAudit, denyMessage } from "../domain/check-and-audit.ts";
import { signToken, verifyToken } from "../domain/hmac.ts";
import { type AppEnv, type GrantProps, originOf } from "../env.ts";
import { PREP_TEXT } from "../mcp/prep-text.ts";
import { errorPage, html, page } from "./html.ts";
import { SCOPE, oauthFor, slugOfResource } from "./server.ts";

const TX_PURPOSE = "consent";
const TX_TTL_MS = 10 * 60 * 1000;

interface ConsentTx {
  /** 認可要求の query (先頭の "?" を含む)。 */
  q: string;
  /** users.id */
  u: string;
  /** 期限 (ms) */
  e: number;
}

function loginRedirect(url: URL): Response {
  const next = `${url.pathname}${url.search}`;
  return new Response(null, { status: 302, headers: { Location: `/login?next=${encodeURIComponent(next)}` } });
}

function deniedRedirect(req: AuthRequest, description: string): string {
  return authorizationErrorRedirect(req, "access_denied", description);
}

/** 認可要求の検証。失敗したら画面か client への redirect を返す。 */
async function parse(env: AppEnv, request: Request): Promise<AuthRequest | Response> {
  try {
    return await oauthFor(env).as.getOAuthApi(env).parseAuthRequest(request);
  } catch (e) {
    if (e instanceof AuthorizationError) {
      if (e.redirectTo) return new Response(null, { status: 302, headers: { Location: e.redirectTo } });
      return errorPage("認可要求が正しくありません", e.description, 400);
    }
    throw e;
  }
}

async function requireViewer(env: AppEnv, request: Request): Promise<Viewer | null> {
  const v = await getViewer(env, request.headers);
  return v && v.mfa ? v : null;
}

export async function handleAuthorize(request: Request, env: AppEnv): Promise<Response> {
  if (request.method === "GET") return show(request, env);
  if (request.method === "POST") return decide(request, env);
  return new Response(null, { status: 405, headers: { Allow: "GET, POST" } });
}

async function show(request: Request, env: AppEnv): Promise<Response> {
  const url = new URL(request.url);
  const parsed = await parse(env, request);
  if (parsed instanceof Response) return parsed;
  const origin = originOf(env);
  const slug = slugOfResource(origin, parsed.resource);
  if (!slug) {
    return errorPage(
      "接続先が分かりません",
      "認可要求に resource (プラグインの MCP の URL) が含まれていないか、一覧に無い URL です。",
      400,
    );
  }

  const viewer = await requireViewer(env, request);
  if (!viewer) return loginRedirect(url);

  const r = await checkAndAudit(env.DB, {
    userId: viewer.appUserId,
    plugin: slug,
    event: "authorize",
    method: "view",
    at: Date.now(),
  });
  if (!r.allowed) {
    return errorPage(
      "このプラグインは使えません",
      denyMessage(r.reason),
      r.reason === "error" ? 503 : 403,
      deniedRedirect(parsed, denyMessage(r.reason)),
    );
  }

  const consent = await oauthFor(env).as.getOAuthApi(env).describeConsent(parsed);
  const plugin = catalog.plugins.find((p) => p.slug === slug)!;
  const tx = await signToken(env.BETTER_AUTH_SECRET, TX_PURPOSE, {
    q: url.search,
    u: viewer.appUserId,
    e: Date.now() + TX_TTL_MS,
  } satisfies ConsentTx);

  const where = consent.redirectIsLoopback
    ? html`この端末の中のアプリ (${consent.redirectHost})`
    : html`<span class="warn">${consent.redirectHost}</span> (外部のサイトです。心当たりが無ければ拒否してください)`;
  const domain = consent.clientDomain ? html`<dt>アプリの発行元</dt><dd>${consent.clientDomain}</dd>` : html``;
  // 取消の効き方の文の正本は PREP_TEXT。手元の pack の無いプラグインには、download の話をしない。
  const revoke = plugin.runtime ? PREP_TEXT.revoke : "許可は、管理者が権限を外すと、次の呼び出しから効かなくなります。";
  // この Worker は利用者の端末に書かない。pack のあるプラグインでは、アプリが prepare_runtime で受け取った pack を
  // 端末に入れられるので、「読むだけ」とは書かない。
  const canDo = plugin.runtime
    ? "このプラグインの skill と参照を読むことと、手元で動かす部品 (script・hook・agent) の pack を受け取ること。pack は、アプリ (Claude Code・Codex) が端末に入れます。このサービスが端末に直接書き込むことはありません。"
    : "このプラグインの skill と参照を読むこと。このサービスが端末に書き込むことはありません。";

  return page(
    "接続の許可",
    html`<h1>「${consent.clientName}」に「${plugin.name}」を使わせますか</h1>
<p class="muted">${viewer.email} としてログインしています。</p>
<dl>
<dt>プラグイン</dt><dd>${plugin.name}</dd>
${domain}
<dt>戻り先</dt><dd>${where}</dd>
<dt>できること</dt><dd>${canDo}</dd>
</dl>
<p class="muted">${revoke}</p>
<form method="post" action="/authorize">
<input type="hidden" name="tx" value="${tx}">
<div class="row">
<button class="primary" type="submit" name="decision" value="approve">許可する</button>
<button type="submit" name="decision" value="deny">拒否する</button>
</div>
</form>`,
  );
}

async function decide(request: Request, env: AppEnv): Promise<Response> {
  const origin = originOf(env);
  // 他のサイトから form を送らせる攻撃 (CSRF) を断る。Origin が無い POST も断る。
  if (request.headers.get("Origin") !== origin) {
    return errorPage("送信元が正しくありません", "この画面から操作してください。", 403);
  }
  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return errorPage("送信内容が読めません", "もう一度、アプリから接続をやり直してください。", 400);
  }
  const decision = form.get("decision");
  const txText = form.get("tx");
  if (typeof txText !== "string" || (decision !== "approve" && decision !== "deny")) {
    return errorPage("送信内容が正しくありません", "もう一度、アプリから接続をやり直してください。", 400);
  }

  const tx = await verifyToken<ConsentTx>(env.BETTER_AUTH_SECRET, TX_PURPOSE, txText);
  if (!tx || typeof tx.q !== "string" || typeof tx.u !== "string" || typeof tx.e !== "number" || tx.e < Date.now()) {
    return errorPage("画面の有効期限が切れました", "もう一度、アプリから接続をやり直してください。", 400);
  }

  const authorizeUrl = new URL(`${origin}/authorize${tx.q}`);
  const viewer = await requireViewer(env, request);
  if (!viewer) return loginRedirect(authorizeUrl);
  if (viewer.appUserId !== tx.u) {
    return errorPage("ログイン中の人が変わりました", "もう一度、アプリから接続をやり直してください。", 403);
  }

  const parsed = await parse(env, new Request(authorizeUrl, { method: "GET" }));
  if (parsed instanceof Response) return parsed;
  const slug = slugOfResource(origin, parsed.resource);
  if (!slug) return errorPage("接続先が分かりません", "一覧に無いプラグインです。", 400);

  if (decision === "deny") {
    return new Response(null, {
      status: 303,
      headers: { Location: deniedRedirect(parsed, "利用者が拒否しました。") },
    });
  }

  // 画面を出してから押すまでの間に権限が外されたかもしれないので、もう一度確かめる。
  const r = await checkAndAudit(env.DB, {
    userId: viewer.appUserId,
    plugin: slug,
    event: "authorize",
    method: "approve",
    at: Date.now(),
  });
  if (!r.allowed) {
    return errorPage(
      "このプラグインは使えません",
      denyMessage(r.reason),
      r.reason === "error" ? 503 : 403,
      deniedRedirect(parsed, denyMessage(r.reason)),
    );
  }

  const props: GrantProps = { userId: viewer.appUserId, plugin: slug };
  const { redirectTo } = await oauthFor(env)
    .as.getOAuthApi(env)
    .completeAuthorization({
      request: parsed,
      userId: viewer.appUserId,
      metadata: { plugin: slug },
      scope: [SCOPE],
      props,
      // 同じ人が別の端末・別のアプリから接続している grant は消さない (プラグインごとの取消は D1 の grants で効く)。
      revokeExistingGrants: false,
    });
  return new Response(null, { status: 303, headers: { Location: redirectTo } });
}
