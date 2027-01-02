// 3点確認と監査 (T05)。MCP の呼び出し・OAuth の認可・token の更新の全部がここを通る。
//
// 不変条件:
//   1. D1 への往復は 1 回 (INSERT … SELECT … RETURNING の 1 文)。
//   2. 判定と監査は同じ文なので、片方だけが失われることはない (SQLite の 1 文は atomic)。
//   3. 失敗したら拒否する (D1 の例外・RETURNING が空・値の形が想定外のどれでも allowed=false)。
//   4. 書く行は audit_log の 1 行と、その index (audit_log_user) の 1 件の計 2 行。
//
// 3点: E6 利用者が active・E10 その利用者にそのプラグインの grant がある・E8 プラグインが公開中。

export type CheckEvent = "mcp" | "authorize" | "token" | "runtime";

export type DenyReason =
  | "no_user"
  | "suspended"
  | "no_plugin"
  | "unpublished"
  | "no_grant"
  | "rate_limited"
  | "error";

export interface CheckInput {
  /** users.id (email は渡さない)。 */
  userId: string;
  /** プラグインの slug。 */
  plugin: string;
  event: CheckEvent;
  /** JSON-RPC の method や grant_type。 */
  method?: string | undefined;
  /** token の hash の先頭 (相関 id)。token そのものは渡さない。 */
  corr?: string | undefined;
  /** 時刻 (ms)。試験で固定できるように外から渡す。 */
  at: number;
}

export interface CheckResult {
  allowed: boolean;
  reason: DenyReason | null;
}

// LEFT JOIN で「行が無い」ことも判定に使う。どれかが欠けても INSERT は必ず 1 行になり、
// 拒否も監査に残る。plugin_id は見つからなければ NULL のまま記録する。
export const CHECK_AND_AUDIT_SQL = `
INSERT INTO audit_log (at, event, user_id, plugin_id, method, allowed, reason, corr)
SELECT ?1, ?2, ?3, p.id, ?5,
  CASE WHEN u.status = 'active' AND p.published = 1 AND g.user_id IS NOT NULL THEN 1 ELSE 0 END,
  CASE
    WHEN u.id IS NULL THEN 'no_user'
    WHEN u.status <> 'active' THEN 'suspended'
    WHEN p.id IS NULL THEN 'no_plugin'
    WHEN p.published <> 1 THEN 'unpublished'
    WHEN g.user_id IS NULL THEN 'no_grant'
    ELSE NULL
  END,
  ?6
FROM (SELECT 1) AS one
LEFT JOIN users u ON u.id = ?3
LEFT JOIN plugins p ON p.slug = ?4
LEFT JOIN grants g ON g.user_id = u.id AND g.plugin_id = p.id
RETURNING allowed, reason`;

const REASONS = new Set<DenyReason>(["no_user", "suspended", "no_plugin", "unpublished", "no_grant"]);

export async function checkAndAudit(db: D1Database, input: CheckInput): Promise<CheckResult> {
  try {
    const row = await db
      .prepare(CHECK_AND_AUDIT_SQL)
      .bind(input.at, input.event, input.userId, input.plugin, input.method ?? null, input.corr ?? null)
      .first<{ allowed: unknown; reason: unknown }>();
    if (!row) return { allowed: false, reason: "error" };
    if (row.allowed === 1 && row.reason === null) return { allowed: true, reason: null };
    if (row.allowed === 0 && typeof row.reason === "string" && REASONS.has(row.reason as DenyReason)) {
      return { allowed: false, reason: row.reason as DenyReason };
    }
    return { allowed: false, reason: "error" };
  } catch (e) {
    // 内容 (SQL・値) は出さず、種類だけを残す。
    console.error("checkAndAudit failed", e instanceof Error ? e.name : typeof e);
    return { allowed: false, reason: "error" };
  }
}

/** 拒否の理由を、利用者に見せてよい短い日本語にする (内部の状態は明かしすぎない)。 */
export function denyMessage(reason: DenyReason | null): string {
  switch (reason) {
    case "rate_limited":
      return "呼び出しが多すぎます。1分ほど待ってから試してください。";
    case "error":
      return "確認に失敗したので拒否しました。しばらくしてから試してください。";
    default:
      return "このプラグインを使う権限がありません。管理者に確認してください。";
  }
}
