// 1 日 1 回の Cron (T09): 日付の印・前日の usage_daily・90 日を過ぎた監査ログの削除・無料枠の 7 割の警告。
// 時刻は 2097 年に固定し、他の試験の行 (今の時刻) と混ざらないようにする。
import { env } from "cloudflare:workers";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { EMAIL_CHANGE_KEEP_DAYS, KV_DELETES, KV_LISTS, PURGE_BATCH, PURGE_MAX_STATEMENTS, runDaily } from "../../src/cron/daily.ts";
import { FREE_LIMITS, REGISTER_DAILY_CAP, WARN_RATIO, dayStartMs, utcDay, warningsFor } from "../../src/cron/limits.ts";

const db = env.DB;
const DAY = 86_400_000;
const TODAY = "2097-05-10";
const T0 = dayStartMs(TODAY);
/** Cron の時刻 (00:05 UTC)。 */
const NOW = T0 + 5 * 60_000;
const YESTERDAY = "2097-05-09";
const Y0 = T0 - DAY;
/** これより前 (at < CUTOFF) の行が 90 日を過ぎた行。 */
const CUTOFF = T0 - 90 * DAY;

interface Row {
  at: number;
  event: string;
  method?: string | null;
  allowed?: 0 | 1;
  userId?: string | null;
  reason?: string | null;
}

async function insertRows(rows: Row[]): Promise<number[]> {
  const res = await db.batch(
    rows.map((r) =>
      db
        .prepare(
          "INSERT INTO audit_log (at, event, user_id, plugin_id, method, allowed, reason, corr) VALUES (?1, ?2, ?3, NULL, ?4, ?5, ?6, NULL) RETURNING id",
        )
        .bind(r.at, r.event, r.userId ?? "u-cron", r.method ?? null, r.allowed ?? 1, r.reason ?? null),
    ),
  );
  return res.map((x) => (x.results[0] as { id: number }).id);
}

/** 同じ行を n 行、1 文で入れる (大量の行の試験用)。 */
async function insertMany(n: number, r: Row): Promise<void> {
  await db
    .prepare(
      `WITH RECURSIVE k(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM k WHERE i < ?1)
       INSERT INTO audit_log (at, event, user_id, plugin_id, method, allowed, reason, corr)
       SELECT ?2, ?3, ?4, NULL, ?5, ?6, NULL, NULL FROM k`,
    )
    .bind(n, r.at, r.event, r.userId ?? "u-cron", r.method ?? null, r.allowed ?? 1)
    .run();
}

async function usageRow(day: string) {
  return db
    .prepare(
      "SELECT calls, denied, d1_rows_written AS d1, db_size_bytes AS size, kv_writes_est AS kv, purge_backlog AS backlog, warnings, computed_at AS computedAt FROM usage_daily WHERE day = ?1",
    )
    .bind(day)
    .first<{ calls: number; denied: number; d1: number; size: number; kv: number; backlog: number; warnings: string; computedAt: number }>();
}

async function mark(day: string): Promise<number | null> {
  const r = await db.prepare("SELECT first_id FROM day_marks WHERE day = ?1").bind(day).first<{ first_id: number }>();
  return r?.first_id ?? null;
}

async function count(sql: string, ...binds: unknown[]): Promise<number> {
  const r = await db.prepare(sql).bind(...binds).first<{ n: number }>();
  return r?.n ?? 0;
}

// 試験ファイルの間では D1 は分かれているが、同じファイルの中では前の試験の行が残る
// (実測で確かめた)。Cron は「表の全体」(最大の id・最初の印) を見るので、試験ごとに空にする。
beforeEach(async () => {
  await db.batch([
    db.prepare("DELETE FROM audit_log"),
    db.prepare("DELETE FROM day_marks"),
    db.prepare("DELETE FROM usage_daily"),
    db.prepare("DELETE FROM counters"),
  ]);
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("時刻の補助", () => {
  it("UTC の日付と、その日の 00:00 の時刻を行き来できる", () => {
    expect(utcDay(NOW)).toBe(TODAY);
    expect(utcDay(T0 - 1)).toBe(YESTERDAY);
    expect(dayStartMs(YESTERDAY)).toBe(Y0);
  });
});

describe("無料枠の 7 割の警告 (warningsFor)", () => {
  const zero = {
    requests: 0,
    d1RowsWritten: 0,
    d1RowsRead: 0,
    kvWrites: 0,
    kvLists: 0,
    kvDeletes: 0,
    dbSizeBytes: 0,
    purgeBacklog: 0,
    registerAttempts: 0,
  };

  it("7 割ちょうどは警告しない。1 つでも超えたら、その項目だけを出す", () => {
    const at70 = {
      requests: FREE_LIMITS.workerRequests * WARN_RATIO,
      d1RowsWritten: FREE_LIMITS.d1RowsWritten * WARN_RATIO,
      d1RowsRead: FREE_LIMITS.d1RowsRead * WARN_RATIO,
      kvWrites: FREE_LIMITS.kvWrites * WARN_RATIO,
      kvLists: FREE_LIMITS.kvLists * WARN_RATIO,
      kvDeletes: FREE_LIMITS.kvDeletes * WARN_RATIO,
      dbSizeBytes: FREE_LIMITS.d1SizeBytes * WARN_RATIO,
      purgeBacklog: 0,
      registerAttempts: REGISTER_DAILY_CAP * WARN_RATIO,
    };
    expect(warningsFor(at70)).toEqual([]);
    expect(warningsFor({ ...zero, requests: 70_001 })).toEqual(["worker_requests:70001/100000"]);
    expect(warningsFor({ ...zero, d1RowsWritten: 70_001 })).toEqual(["d1_rows_written:70001/100000"]);
    expect(warningsFor({ ...zero, d1RowsRead: 3_500_005 })).toEqual(["d1_rows_read:3500005/5000000"]);
    expect(warningsFor({ ...zero, kvWrites: 701 })).toEqual(["kv_writes:701/1000"]);
    // KV の list と delete は、書込みと別の上限 (1 日 1,000 回ずつ) で見る。
    expect(warningsFor({ ...zero, kvLists: 701 })).toEqual(["kv_lists:701/1000"]);
    expect(warningsFor({ ...zero, kvDeletes: 701 })).toEqual(["kv_deletes:701/1000"]);
    const size = Math.floor(FREE_LIMITS.d1SizeBytes * WARN_RATIO) + 1;
    expect(warningsFor({ ...zero, dbSizeBytes: size })).toEqual([`d1_size_bytes:${size}/${FREE_LIMITS.d1SizeBytes}`]);
    expect(warningsFor({ ...zero, registerAttempts: 141 })).toEqual(["register_attempts:141/200"]);
  });

  it("消しきれなかった監査ログが残ったら、それも警告にする", () => {
    expect(warningsFor({ ...zero, purgeBacklog: 3 })).toEqual(["purge_backlog:3"]);
  });

  it("D1 の大きさの上限は 1 database あたりの 500 MB で見る", () => {
    expect(FREE_LIMITS.d1SizeBytes).toBe(500 * 1024 * 1024);
  });
});

describe("前日の集計 (runDaily)", () => {
  it("集計値が、前日の監査ログの行数と合う", async () => {
    // 前々日・前日・今日の行。前日の分だけが数えられる。
    await insertRows([
      { at: Y0 - 1, event: "mcp" },
      { at: Y0 - 1, event: "token", method: "refresh_token" },
    ]);
    const yIds = await insertRows([
      ...Array.from({ length: 5 }, () => ({ at: Y0 + 1000, event: "mcp", method: "tools/call" })),
      { at: Y0 + 2000, event: "mcp", method: "tools/call", allowed: 0 as const },
      { at: Y0 + 2000, event: "mcp", method: "initialize", allowed: 0 as const },
      { at: Y0 + 3000, event: "authorize", method: "view" },
      { at: Y0 + 3000, event: "authorize", method: "approve" },
      { at: Y0 + 3000, event: "authorize", method: "approve", allowed: 0 as const },
      { at: Y0 + 4000, event: "token", method: "authorization_code" },
      { at: Y0 + 4000, event: "token", method: "refresh_token" },
      { at: Y0 + 4000, event: "token", method: "refresh_token" },
      { at: Y0 + 4000, event: "token", method: "refresh_token" },
      { at: Y0 + 4000, event: "token", method: "refresh_token", allowed: 0 as const },
      { at: Y0 + 5000, event: "register", method: "register", userId: null },
      { at: Y0 + 5000, event: "register", method: "register", userId: null },
      { at: T0 - 1, event: "admin", method: "grant", userId: "u-admin" },
    ]);
    const tIds = await insertRows([
      { at: T0, event: "mcp" },
      { at: T0 + 60_000, event: "mcp" },
    ]);

    const r = await runDaily(db, NOW);

    // 監査ログから直接数えた値と同じになる。
    const inYesterday = "FROM audit_log WHERE at >= ?1 AND at < ?2";
    const calls = await count(`SELECT COUNT(*) AS n ${inYesterday} AND event = 'mcp'`, Y0, T0);
    const denied = await count(`SELECT COUNT(*) AS n ${inYesterday} AND event = 'mcp' AND allowed = 0`, Y0, T0);
    const rows = await count(`SELECT COUNT(*) AS n ${inYesterday}`, Y0, T0);
    expect([calls, denied, rows]).toEqual([7, 2, yIds.length]);

    expect(r.day).toBe(YESTERDAY);
    expect(r.calls).toBe(calls);
    expect(r.denied).toBe(denied);
    expect(r.auditRows).toBe(rows);
    // 承認 1×1 + code の交換 1×2 + 更新 3×2 + client の登録 2×1 (拒否された行は書込みを生まない)。
    expect(r.kvWritesEst).toBe(1 + 2 + 6 + 2);
    // 拒否された更新 1 回は、ライブラリが grant を切る (list 1 回、delete は見込みで 3 回)。
    expect(r.kvListsEst).toBe(KV_LISTS.tokenDenied);
    expect(r.kvDeletesEst).toBe(KV_DELETES.refreshDenied);
    // 監査の行は本体と索引 (audit_log_user) の 2 行ずつ。90 日を過ぎた行は無い。
    expect(r.d1RowsWritten).toBe(rows * 2);
    expect(r.d1RowsRead).toBe(calls * 5);
    expect(r.purged).toBe(0);
    expect(r.purgeBacklog).toBe(0);
    expect(r.warnings).toEqual([]);

    const u = await usageRow(YESTERDAY);
    expect(u).toMatchObject({ calls: 7, denied: 2, d1: rows * 2, kv: 11, backlog: 0, warnings: "[]", computedAt: NOW });
    expect(u!.size).toBeGreaterThan(0);

    // 印は「その日の最初の id」。
    expect(await mark(YESTERDAY)).toBe(yIds[0]);
    expect(await mark(TODAY)).toBe(tIds[0]);
  });

  it("KV の list と delete を、接続の一覧・切断と、拒否された token の発行から見積もる", async () => {
    await insertRows([
      { at: Y0 + 1, event: "account", method: "connection.list" },
      { at: Y0 + 1, event: "admin", method: "connection.list", userId: "u-member" },
      { at: Y0 + 2, event: "account", method: "connection.revoke" },
      { at: Y0 + 3, event: "token", method: "authorization_code", allowed: 0, reason: "no_grant" },
      { at: Y0 + 3, event: "token", method: "refresh_token", allowed: 0, reason: "suspended" },
      // D1 の失敗 (reason='error') は grant を切らないので、list も delete も生まない。
      { at: Y0 + 4, event: "token", method: "refresh_token", allowed: 0, reason: "error" },
      // 許可された token の発行は書込みだけ。
      { at: Y0 + 5, event: "token", method: "refresh_token" },
    ]);
    const r = await runDaily(db, NOW);
    expect(r.kvListsEst).toBe(2 * KV_LISTS.connectionList + KV_LISTS.connectionRevoke + 2 * KV_LISTS.tokenDenied);
    expect(r.kvDeletesEst).toBe(KV_DELETES.connectionRevoke + KV_DELETES.codeDenied + KV_DELETES.refreshDenied);
    expect(r.kvWritesEst).toBe(2);
    expect(r.warnings).toEqual([]);
  });

  it("KV の list が 7 割を超えた日は、warnings に kv_lists を残す", async () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    await insertMany(701, { at: Y0 + 10, event: "account", method: "connection.list" });
    const r = await runDaily(db, NOW);
    expect(r.kvListsEst).toBe(701);
    expect(r.warnings).toEqual(["kv_lists:701/1000"]);
    expect(JSON.parse((await usageRow(YESTERDAY))!.warnings)).toEqual(["kv_lists:701/1000"]);
    expect(warn).toHaveBeenCalledTimes(1);
  });

  it("前日の印が先にあれば、at ではなく印の id の範囲で数え、印は書き換えない", async () => {
    const ids = await insertRows([
      { at: Y0 + 1, event: "mcp" },
      { at: Y0 + 2, event: "mcp" },
      { at: Y0 + 3, event: "mcp" },
    ]);
    // 前日の Cron が「今日」として書いた印 (2 行目から)。
    await db.prepare("INSERT INTO day_marks (day, first_id) VALUES (?1, ?2)").bind(YESTERDAY, ids[1]).run();
    const r = await runDaily(db, NOW);
    expect(r.calls).toBe(2);
    expect(await mark(YESTERDAY)).toBe(ids[1]);
  });

  it("前日に何も無ければ 0 を書き、今日の印は次に振られる id になる", async () => {
    const before = await insertRows([{ at: Y0 - DAY, event: "mcp" }]);
    const r = await runDaily(db, NOW);
    expect(r).toMatchObject({ calls: 0, denied: 0, auditRows: 0, kvWritesEst: 0, d1RowsWritten: 0 });
    expect(await mark(TODAY)).toBe(before[0]! + 1);
    // Cron の後に入った行は今日の範囲に入る。
    const [after] = await insertRows([{ at: NOW + 1, event: "mcp" }]);
    expect(after).toBeGreaterThanOrEqual((await mark(TODAY))!);
  });

  it("KV の書込みが 7 割を超えた日は警告を出し、usage_daily にも残す", async () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    // 更新 350 回 = 700 回 (ちょうど 7 割) は警告しない。
    await insertMany(350, { at: Y0 + 10, event: "token", method: "refresh_token" });
    const ok = await runDaily(db, NOW);
    expect(ok.kvWritesEst).toBe(700);
    expect(ok.warnings).toEqual([]);
    expect(warn).not.toHaveBeenCalled();

    // 1 回増やして 702 回にすると警告になる (翌日の Cron として流す)。
    await insertMany(351, { at: T0 + 10, event: "token", method: "refresh_token" });
    const over = await runDaily(db, NOW + DAY);
    expect(over.day).toBe(TODAY);
    expect(over.kvWritesEst).toBe(702);
    expect(over.warnings).toEqual(["kv_writes:702/1000"]);
    expect(JSON.parse((await usageRow(TODAY))!.warnings)).toEqual(["kv_writes:702/1000"]);
    expect(warn).toHaveBeenCalledTimes(1);
    expect(String(warn.mock.calls[0]!.join(" "))).toContain("kv_writes:702/1000");
  });

  it("同じ日にもう一度流しても、集計と印は変わらない", async () => {
    await insertRows([
      { at: Y0 + 1, event: "mcp" },
      { at: Y0 + 2, event: "mcp", allowed: 0 },
      { at: Y0 + 3, event: "token", method: "refresh_token" },
      { at: T0 + 1, event: "mcp" },
    ]);
    const first = await runDaily(db, NOW);
    const marks = [await mark(YESTERDAY), await mark(TODAY)];
    const second = await runDaily(db, NOW + 60_000);
    expect(second).toMatchObject({
      calls: first.calls,
      denied: first.denied,
      auditRows: first.auditRows,
      kvWritesEst: first.kvWritesEst,
      d1RowsWritten: first.d1RowsWritten,
      purged: 0,
    });
    expect([await mark(YESTERDAY), await mark(TODAY)]).toEqual(marks);
    expect(await count("SELECT COUNT(*) AS n FROM usage_daily WHERE day = ?1", YESTERDAY)).toBe(1);
  });
});

describe("90 日を過ぎた監査ログの削除", () => {
  it("90 日を過ぎた行だけを消し、消した行を D1 の書込みに数える", async () => {
    const [old1, old2] = await insertRows([
      { at: CUTOFF - DAY, event: "mcp" },
      { at: CUTOFF - 1, event: "admin", method: "audit.delete", userId: null },
    ]);
    const [keep] = await insertRows([{ at: CUTOFF, event: "mcp" }]);
    await insertRows([{ at: Y0 + 1, event: "mcp" }]);

    const r = await runDaily(db, NOW);
    expect(r.purged).toBe(2);
    expect(r.purgeBacklog).toBe(0);
    const left = await db
      .prepare("SELECT id FROM audit_log WHERE id IN (?1, ?2, ?3)")
      .bind(old1, old2, keep)
      .all<{ id: number }>();
    expect(left.results.map((x) => x.id)).toEqual([keep]);
    // 前日の 1 行 ×2 + 消した 2 行 ×2。
    expect(r.d1RowsWritten).toBe(1 * 2 + 2 * 2);
  });

  it("1 回で消しきれない分は残りの件数を usage_daily に書き、次の回に続きを消す", async () => {
    const limit = PURGE_BATCH * PURGE_MAX_STATEMENTS;
    await insertMany(limit + 5, { at: CUTOFF - DAY, event: "mcp" });
    await insertRows([{ at: Y0 + 1, event: "mcp" }]);

    const r = await runDaily(db, NOW);
    expect(r.purged).toBe(limit);
    expect(r.purgeBacklog).toBe(5);
    expect(r.warnings).toEqual(["purge_backlog:5"]);
    expect((await usageRow(YESTERDAY))!.backlog).toBe(5);

    // 同じ日の 2 回目: 残りを消し、消した分の書込みは前の回の分に足していく。
    const again = await runDaily(db, NOW + 60_000);
    expect(again.purged).toBe(5);
    expect(again.purgeBacklog).toBe(0);
    expect(again.d1RowsWritten).toBe(1 * 2 + (limit + 5) * 2);
    expect(await count("SELECT COUNT(*) AS n FROM audit_log WHERE at < ?1", CUTOFF)).toBe(0);
  });

  it("いちばん新しい行は消さない (id を使い回させず、日付の印をずらさない)", async () => {
    const [only] = await insertRows([{ at: CUTOFF - DAY, event: "mcp" }]);
    const r = await runDaily(db, NOW);
    expect(r.purged).toBe(0);
    expect(await count("SELECT COUNT(*) AS n FROM audit_log WHERE id = ?1", only)).toBe(1);
    // 今日の印は、その行の次の id。
    expect(await mark(TODAY)).toBe(only! + 1);
  });

  it("90 日より前の日付の印と、400 日より前の usage_daily も片付ける", async () => {
    await db.batch([
      db.prepare("INSERT INTO day_marks (day, first_id) VALUES ('2097-01-01', 1), (?1, 2)").bind(utcDay(CUTOFF)),
      db
        .prepare(
          "INSERT INTO usage_daily (day, calls, denied, d1_rows_written, db_size_bytes, kv_writes_est, purge_backlog, computed_at) VALUES ('2096-01-01', 0, 0, 0, 0, 0, 0, 0), ('2096-12-01', 0, 0, 0, 0, 0, 0, 0)",
        ),
    ]);
    await runDaily(db, NOW);
    expect(await mark("2097-01-01")).toBeNull();
    expect(await mark(utcDay(CUTOFF))).toBe(2);
    expect(await usageRow("2096-01-01")).toBeNull();
    expect(await usageRow("2096-12-01")).not.toBeNull();
  });
});

describe("メールアドレスの変更の申請の掃除", () => {
  it("申請から 30 日を過ぎたものだけを消し、監査には残さない", async () => {
    const limit = NOW - EMAIL_CHANGE_KEEP_DAYS * DAY;
    const ids = ["u-ecr-old", "u-ecr-edge", "u-ecr-new"];
    await db.batch([
      ...ids.map((id) =>
        db.prepare("INSERT INTO users (id, email, status, role, created_at) VALUES (?1, ?1 || '@example.test', 'active', 'member', 0)").bind(id),
      ),
      db
        .prepare(
          "INSERT INTO email_change_requests (user_id, new_email, created_at) VALUES (?1, 'old@example.test', ?4), (?2, 'edge@example.test', ?5), (?3, 'new@example.test', ?6)",
        )
        .bind(...ids, limit - 1, limit, NOW - DAY),
    ]);
    await runDaily(db, NOW);
    const left = await db.prepare("SELECT user_id FROM email_change_requests ORDER BY user_id").all<{ user_id: string }>();
    expect(left.results.map((r) => r.user_id)).toEqual(["u-ecr-edge", "u-ecr-new"]);
    expect(await count("SELECT COUNT(*) AS n FROM audit_log WHERE method LIKE 'email.%'")).toBe(0);
  });
});

describe("/register の日ごとの回数", () => {
  const counter = async (day: string) =>
    (await db.prepare("SELECT n FROM counters WHERE day = ?1 AND name = 'register'").bind(day).first<{ n: number }>())
      ?.n ?? null;

  it("前日の試行が上限の 7 割を超えたら警告し、前日より古い回数を消す", async () => {
    await db
      .prepare("INSERT INTO counters (day, name, n) VALUES ('2097-05-01', 'register', 5), (?1, 'register', 150), (?2, 'register', 3)")
      .bind(YESTERDAY, TODAY)
      .run();
    const r = await runDaily(db, NOW);
    expect(r.registerAttempts).toBe(150);
    expect(r.warnings).toContain("register_attempts:150/200");
    expect(await counter("2097-05-01")).toBeNull();
    // 前日の回数は残す (同じ日にもう一度流しても、同じ警告が出る)。
    expect(await counter(YESTERDAY)).toBe(150);
    expect(await counter(TODAY)).toBe(3);
    const again = await runDaily(db, NOW);
    expect(again.warnings).toEqual(r.warnings);
  });

  it("前日に登録が無ければ 0 で、警告もしない", async () => {
    const r = await runDaily(db, NOW);
    expect(r.registerAttempts).toBe(0);
    expect(r.warnings).toEqual([]);
  });
});
