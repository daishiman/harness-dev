// 1 日 1 回の Cron (T09)。00:00 UTC (D1 の日次の上限が戻る時刻) の直後に動く。
//
// 1. 日付の印 (day_marks): 前日と今日の「最初の監査ログ id」を書く。audit_log には日時の索引が無いので、
//    日付で数える・絞るときは、この印で id の範囲に直す (管理 UI の監査の日付の絞り込みも同じ印を使う)。
// 2. 前日の usage_daily: 呼び出し数・拒否の数・D1 の書込みと読み取り・KV の書込みを見積もって 1 行にする。
//    KV の list と delete も見積もる (上限は書込みと別に 1 日 1,000 回ずつ)。この 2 つは usage_daily の列に無いので、
//    7 割を超えた日の warnings にだけ残る。
// 3. 90 日を過ぎた監査ログを、id の小さい順に 1,000 行ずつ消す。消しきれなかった残りは usage_daily に書く。
// 4. 無料枠の 7 割を超えた項目 (と /register の試行の 1 日の上限の 7 割) を warnings に入れ、
//    Workers Logs にも警告を出す。
//
// 同じ日に何度流しても結果は同じ (印は最初の値を保ち、usage_daily は前日の 1 行を上書きする)。
import type { AppEnv } from "../env.ts";
import { DAY_MS, READS_PER_CALL, addDays, dayStartMs, utcDay, warningsFor } from "./limits.ts";

export const RETENTION_DAYS = 90;
/** 稼働状況の画面が読める日数 (/api/usage の days の上限) と合わせる。 */
export const USAGE_KEEP_DAYS = 400;
/** メールアドレスの変更の申請を待つ日数 (docs/personal-data.md 1b)。過ぎた申請は消し、監査には残さない。 */
export const EMAIL_CHANGE_KEEP_DAYS = 30;
export const PURGE_BATCH = 1000;
/**
 * 1 回の Cron で消す文の数の上限。いつもは 90 日前の 1 日分だけを消すので足りる。
 * 1 回で消しすぎると、その日の D1 の書込み (10 万行) を削除だけで使ってしまう。
 */
export const PURGE_MAX_STATEMENTS = 10;

/**
 * KV の書込みの回数 (workers-oauth-provider 1.2.4 の実装で確かめた値)。
 * 新しい認可は「承認で grant を 1 回 + code の交換で grant の更新と token の 2 回」の計 3 回。
 * token の更新も grant の更新と新しい token の 2 回。client の登録は 1 回。拒否された行は書込みを生まない。
 */
export const KV_WRITES = { approve: 1, authorizationCode: 2, refreshToken: 2, register: 1 } as const;

/**
 * KV の list と delete の回数 (同じく 1.2.4 で確かめた値。src/oauth/connections.ts の説明と合わせる)。
 * - 接続の一覧 (connection.list): list 1 回。
 * - 接続を切る (connection.revoke): その接続の token の list 1 回、delete は grant 1 回 + token の数。
 *   token は更新のたびに 1 つ増え、7 日で切れる。数は監査から分からないので、見込みとして 2 を足す。
 * - 拒否された token の発行 (reason が 'error' 以外): ライブラリが grant を切る (revokeGrant)。
 *   code の交換ではまだ token が無いので delete は grant の 1 回、更新では接続を切るのと同じ見込み。
 *   reason='error' (D1 の失敗) は temporarily_unavailable を返すだけで、切らない。
 * 監査に残らない削除 (使い回された code を見つけたときの revokeGrant) は入らない。
 */
export const KV_LISTS = { connectionList: 1, connectionRevoke: 1, tokenDenied: 1 } as const;
export const KV_DELETES = { connectionRevoke: 3, codeDenied: 1, refreshDenied: 3 } as const;

/** 監査の 1 行で、D1 に書く行の数 (本体と索引 audit_log_user)。消すときも同じ。 */
export const ROWS_PER_AUDIT = 2;

export interface DailyResult {
  /** 集計した日 (前日)。 */
  day: string;
  calls: number;
  denied: number;
  /** 前日の監査ログの行数 (MCP・OAuth・管理の全部)。 */
  auditRows: number;
  kvWritesEst: number;
  kvListsEst: number;
  kvDeletesEst: number;
  d1RowsWritten: number;
  d1RowsRead: number;
  dbSizeBytes: number;
  /** この回に消した行数。 */
  purged: number;
  purgeBacklog: number;
  /** 前日の /register の試行の回数。 */
  registerAttempts: number;
  warnings: string[];
}

interface Counts {
  rows: number;
  calls: number;
  denied: number;
  kv: number;
  kvLists: number;
  kvDeletes: number;
  prevWrites: number | null;
}

export async function runDaily(db: D1Database, now: number): Promise<DailyResult> {
  const today = utcDay(now);
  const day = addDays(today, -1);
  let size = 0;
  const seeSize = (meta: D1Meta | undefined) => {
    if (meta && typeof meta.size_after === "number") size = Math.max(size, meta.size_after);
  };

  // --- 1. 日付の印 ------------------------------------------------------------------------------
  const m = await db
    .prepare(
      `SELECT (SELECT first_id FROM day_marks WHERE day = ?1) AS y,
              (SELECT first_id FROM day_marks WHERE day = ?2) AS t,
              (SELECT MAX(first_id) FROM day_marks WHERE day < ?1) AS prev,
              (SELECT COALESCE(MAX(id), 0) FROM audit_log) AS maxId,
              (SELECT n FROM counters WHERE day = ?1 AND name = 'register') AS reg`,
    )
    .bind(day, today)
    .first<{ y: number | null; t: number | null; prev: number | null; maxId: number; reg: number | null }>();
  const maxId = m?.maxId ?? 0;
  // 行が無いときの印は「次に振られる id」。いちばん新しい行は消さない (下の 3) ので、id は使い回されない。
  const next = maxId + 1;
  /** fromId 以降で、時刻 start 以後の最初の id。id の順に読み、見つかったところで止まる。 */
  const firstFrom = async (fromId: number, start: number): Promise<number> => {
    const r = await db
      .prepare("SELECT id FROM audit_log WHERE id >= ?1 AND at >= ?2 ORDER BY id LIMIT 1")
      .bind(fromId, start)
      .first<{ id: number }>();
    return r?.id ?? next;
  };
  // 前日の印は、ふつうは前日の Cron が「今日」として書いている。無いとき (初回・Cron が止まった日) だけ探す。
  const yFirst = m?.y ?? (await firstFrom(m?.prev ?? 0, dayStartMs(day)));
  const tFirst = m?.t ?? (await firstFrom(yFirst, dayStartMs(today)));
  await db
    .prepare("INSERT OR IGNORE INTO day_marks (day, first_id) VALUES (?1, ?2), (?3, ?4)")
    .bind(day, yFirst, today, tFirst)
    .run();

  // --- 2. 前日の数 ------------------------------------------------------------------------------
  const counted = await db
    .prepare(
      `SELECT COUNT(*) AS rows,
         COALESCE(SUM(event = 'mcp'), 0) AS calls,
         COALESCE(SUM(event = 'mcp' AND allowed = 0), 0) AS denied,
         COALESCE(SUM(CASE WHEN allowed <> 1 THEN 0
           WHEN event = 'authorize' AND method = 'approve' THEN ?3
           WHEN event = 'token' AND method = 'authorization_code' THEN ?4
           WHEN event = 'token' AND method = 'refresh_token' THEN ?5
           WHEN event = 'register' THEN ?6
           ELSE 0 END), 0) AS kv,
         COALESCE(SUM(CASE
           WHEN allowed = 1 AND method = 'connection.list' THEN ?8
           WHEN allowed = 1 AND method = 'connection.revoke' THEN ?9
           WHEN event = 'token' AND allowed = 0 AND reason IS NOT 'error' THEN ?10
           ELSE 0 END), 0) AS kvLists,
         COALESCE(SUM(CASE
           WHEN allowed = 1 AND method = 'connection.revoke' THEN ?11
           WHEN event = 'token' AND allowed = 0 AND reason IS NOT 'error' AND method = 'authorization_code' THEN ?12
           WHEN event = 'token' AND allowed = 0 AND reason IS NOT 'error' AND method = 'refresh_token' THEN ?13
           ELSE 0 END), 0) AS kvDeletes,
         (SELECT d1_rows_written FROM usage_daily WHERE day = ?7) AS prevWrites
       FROM audit_log WHERE id >= ?1 AND id < ?2`,
    )
    .bind(
      yFirst,
      tFirst,
      KV_WRITES.approve,
      KV_WRITES.authorizationCode,
      KV_WRITES.refreshToken,
      KV_WRITES.register,
      day,
      KV_LISTS.connectionList,
      KV_LISTS.connectionRevoke,
      KV_LISTS.tokenDenied,
      KV_DELETES.connectionRevoke,
      KV_DELETES.codeDenied,
      KV_DELETES.refreshDenied,
    )
    .all<Counts>();
  seeSize(counted.meta);
  const c = counted.results[0] ?? { rows: 0, calls: 0, denied: 0, kv: 0, kvLists: 0, kvDeletes: 0, prevWrites: null };

  // --- 3. 90 日を過ぎた監査ログ -------------------------------------------------------------------
  const cutoffDay = addDays(today, -RETENTION_DAYS);
  const cutoff = dayStartMs(cutoffDay);
  // 消す行の id の上限: 90 日前の日の印 (それより前の id の行は、どれも cutoff より前に書かれた) と、
  // いちばん新しい行の id (これは残す)。at < cutoff の条件で、印がずれていても 90 日以内の行は消さない。
  const upper = await db
    .prepare("SELECT MIN(first_id) AS id FROM day_marks WHERE day >= ?1")
    .bind(cutoffDay)
    .first<{ id: number | null }>();
  const bound = Math.min(upper?.id ?? next, maxId);
  let purged = 0;
  let last = 0;
  let statements = 0;
  while (statements < PURGE_MAX_STATEMENTS) {
    const res = await db
      .prepare(
        "DELETE FROM audit_log WHERE id IN (SELECT id FROM audit_log WHERE id < ?1 AND at < ?2 ORDER BY id LIMIT ?3)",
      )
      .bind(bound, cutoff, PURGE_BATCH)
      .run();
    statements += 1;
    last = res.meta.changes ?? 0;
    purged += last;
    seeSize(res.meta);
    if (last < PURGE_BATCH) break;
  }
  let purgeBacklog = 0;
  if (last === PURGE_BATCH) {
    const left = await db
      .prepare("SELECT COUNT(*) AS n FROM audit_log WHERE id < ?1 AND at < ?2")
      .bind(bound, cutoff)
      .first<{ n: number }>();
    purgeBacklog = left?.n ?? 0;
  }
  await db.batch([
    db.prepare("DELETE FROM day_marks WHERE day < ?1").bind(cutoffDay),
    // 日ごとの回数は前日と今日の分だけを残す (前日の分は、同じ日にもう一度流したときの警告に使う)。
    db.prepare("DELETE FROM counters WHERE day < ?1").bind(day),
    db.prepare("DELETE FROM usage_daily WHERE day < ?1").bind(addDays(today, -USAGE_KEEP_DAYS)),
    db.prepare("DELETE FROM email_change_requests WHERE created_at < ?1").bind(now - EMAIL_CHANGE_KEEP_DAYS * DAY_MS),
  ]);

  // --- 4. 見積りと警告 ----------------------------------------------------------------------------
  const auditWrites = c.rows * ROWS_PER_AUDIT;
  // 同じ日の 2 回目以降は、前の回に消した分の書込みを引き継いで足す (消した行は二度と数えられないため)。
  const prevPurgeWrites = c.prevWrites === null ? 0 : Math.max(0, c.prevWrites - auditWrites);
  const result: DailyResult = {
    day,
    calls: c.calls,
    denied: c.denied,
    auditRows: c.rows,
    kvWritesEst: c.kv,
    kvListsEst: c.kvLists,
    kvDeletesEst: c.kvDeletes,
    d1RowsWritten: auditWrites + prevPurgeWrites + purged * ROWS_PER_AUDIT,
    d1RowsRead: c.calls * READS_PER_CALL,
    dbSizeBytes: size,
    purged,
    purgeBacklog,
    registerAttempts: m?.reg ?? 0,
    warnings: [],
  };
  result.warnings = warningsFor({
    requests: result.auditRows,
    d1RowsWritten: result.d1RowsWritten,
    d1RowsRead: result.d1RowsRead,
    kvWrites: result.kvWritesEst,
    kvLists: result.kvListsEst,
    kvDeletes: result.kvDeletesEst,
    dbSizeBytes: result.dbSizeBytes,
    purgeBacklog: result.purgeBacklog,
    registerAttempts: result.registerAttempts,
  });

  await db
    .prepare(
      `INSERT INTO usage_daily (day, calls, denied, d1_rows_written, db_size_bytes, kv_writes_est, purge_backlog, warnings, computed_at)
       VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)
       ON CONFLICT (day) DO UPDATE SET calls = excluded.calls, denied = excluded.denied,
         d1_rows_written = excluded.d1_rows_written, db_size_bytes = excluded.db_size_bytes,
         kv_writes_est = excluded.kv_writes_est, purge_backlog = excluded.purge_backlog,
         warnings = excluded.warnings, computed_at = excluded.computed_at`,
    )
    .bind(
      day,
      result.calls,
      result.denied,
      result.d1RowsWritten,
      result.dbSizeBytes,
      result.kvWritesEst,
      result.purgeBacklog,
      JSON.stringify(result.warnings),
      now,
    )
    .run();

  if (result.warnings.length > 0) {
    // 数値と key だけを出す (利用者の情報は含まない)。Workers Logs と自動通知で気付けるようにする。
    console.warn(`usage_daily ${day}: 無料枠の7割を超えた項目があります`, result.warnings.join(", "));
  }
  return result;
}

/** Worker の scheduled handler から呼ぶ。失敗は投げ直し、Cron の失敗として Workers Logs に残す。 */
export async function onScheduled(controller: ScheduledController, env: AppEnv): Promise<void> {
  try {
    await runDaily(env.DB, controller.scheduledTime);
  } catch (e) {
    console.error("cron: daily failed", e instanceof Error ? e.message : String(e));
    throw e;
  }
}
