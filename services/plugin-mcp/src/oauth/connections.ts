// 利用者の MCP の接続 (OAuth の grant) を読む・切る (アカウントの画面と、管理者の利用者の画面が使う)。
//
// 接続は KV (OAUTH_KV) にある。使えるかどうかは毎回 D1 の 3 点確認で決まる (src/domain/check-and-audit.ts) ので、
// ここで切るのは「その接続の token を使えなくする」ことだけ。D1 の権限 (grants の表) は残り、本人はつなぎ直せる。
// runtime pack の download の token (src/runtime/token.ts) は接続の id を持たないので、切る前に出した分は期限まで使える
// (利用者に見せる文は PREP_TEXT.revokeConnection)。
//
// KV の回数 (workers-oauth-provider 1.2.4 の実装で確かめた値。Cron の見積り KV_LISTS・KV_DELETES と合わせる):
//   - 一覧: list 1 回 + 接続ごとに get 1 回 + つないだアプリ (client) ごとに get 1 回。
//   - 切る: get 1 回 (在るかの確認) + list 1 回 (その接続の token) + delete (token の数 + grant の 1 回)。
//     在るかを先に確かめるのは、無い id でも revokeGrant は list と delete を 1 回ずつ使うため。
import type { AppEnv } from "../env.ts";
import { oauthFor } from "./server.ts";

/** 一覧に出す接続の数の上限。1 人がこれより多く持つことは、ふつう無い (Claude Code と Codex で数個)。 */
export const CONNECTIONS_MAX = 100;
/** つないだアプリが名乗った名前 (client_name) を、画面に出す前に切る長さ。 */
export const CLIENT_NAME_MAX = 80;
/** grant の id の形 (ライブラリが作る英数字の id)。形の違うものは KV を引かずに「見つからない」にする。 */
export const GRANT_ID_RE = /^[A-Za-z0-9_-]{1,128}$/;

export interface Connection {
  /** grant の id。切るときに使う (監査ログには残さない)。 */
  id: string;
  /** どのプラグインへの接続か (slug)。古い形の grant で読めないときは null。 */
  plugin: string | null;
  /** つないだアプリが名乗った名前 (Claude Code など)。名乗っていない・登録が消えたときは null。 */
  client: string | null;
  /** つないだ日時 (ms)。 */
  createdAt: number;
  /** つながずにいると切れる日時 (ms)。token を更新するたびに延びる。期限の無い grant は null。 */
  expiresAt: number | null;
}

export interface ConnectionList {
  connections: Connection[];
  /** CONNECTIONS_MAX より多くて、残りを出していない。 */
  truncated: boolean;
}

function pluginOf(metadata: unknown): string | null {
  if (typeof metadata !== "object" || metadata === null) return null;
  const p = (metadata as { plugin?: unknown }).plugin;
  return typeof p === "string" ? p : null;
}

function clientLabel(name: unknown): string | null {
  if (typeof name !== "string") return null;
  const t = name.replace(/\s+/g, " ").trim();
  if (t === "") return null;
  return t.length > CLIENT_NAME_MAX ? `${t.slice(0, CLIENT_NAME_MAX - 1)}…` : t;
}

/** userId は users.id (アプリの内部 ID。authorize.ts が grant の userId に入れる値)。新しい順に返す。 */
export async function listConnections(env: AppEnv, userId: string): Promise<ConnectionList> {
  const helpers = oauthFor(env).as.getOAuthApi(env);
  const page = await helpers.listUserGrants(userId, { limit: CONNECTIONS_MAX });
  // 同じアプリの接続が並ぶので、client は 1 回だけ引く。
  const names = new Map<string, Promise<string | null>>();
  const nameOf = (clientId: string) => {
    let p = names.get(clientId);
    if (!p) {
      p = helpers.lookupClient(clientId).then(
        (c) => clientLabel(c?.clientName),
        () => null,
      );
      names.set(clientId, p);
    }
    return p;
  };
  const connections = await Promise.all(
    page.items.map(async (g) => ({
      id: g.id,
      plugin: pluginOf(g.metadata),
      client: await nameOf(g.clientId),
      createdAt: g.createdAt * 1000,
      expiresAt: typeof g.expiresAt === "number" ? g.expiresAt * 1000 : null,
    })),
  );
  connections.sort((a, b) => b.createdAt - a.createdAt);
  return { connections, truncated: page.cursor !== undefined };
}

/**
 * 1 つの接続を切る。その人の接続でなければ (無い・別の人の id) null を返し、KV は消さない。
 * 切れたときは、その接続のプラグインの slug (読めないときは null) を返す。
 *
 * grant の key の形 `grant:<userId>:<grantId>` はライブラリ (1.2.4) の内部の決まり。
 * 形が変わると「在るのに見つからない」になるので、test/oauth/flow.test.ts で切れることを確かめている。
 */
export async function revokeConnection(
  env: AppEnv,
  userId: string,
  grantId: string,
): Promise<{ plugin: string | null } | null> {
  if (!GRANT_ID_RE.test(grantId)) return null;
  const grant = await env.OAUTH_KV.get<{ userId?: unknown; metadata?: unknown }>(`grant:${userId}:${grantId}`, {
    type: "json",
  });
  if (!grant || grant.userId !== userId) return null;
  await oauthFor(env).as.getOAuthApi(env).revokeGrant(grantId, userId);
  return { plugin: pluginOf(grant.metadata) };
}
