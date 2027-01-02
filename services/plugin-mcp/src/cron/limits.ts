// Cloudflare Free の 1 日の上限と、その 7 割で出す警告 (T09)。
// 出典: Workers の limits (requests 100,000/日)、D1 の limits (書込み 100,000 行/日・読み取り 5,000,000 行/日・
// 1 database 500 MB)、KV の limits (書込み・削除・一覧がそれぞれ 1,000 回/日。読み取りは 100,000 回/日で、先に効かない)。数値は system-spec の database 章・infrastructure 章に合わせる。

export const FREE_LIMITS = {
  workerRequests: 100_000,
  d1RowsWritten: 100_000,
  d1RowsRead: 5_000_000,
  kvWrites: 1_000,
  kvLists: 1_000,
  kvDeletes: 1_000,
  /** Free の D1 は 1 database あたり 500 MB (account 合計は 5 GB だが、先に効くのはこちら)。 */
  d1SizeBytes: 500 * 1024 * 1024,
} as const;

/** これを「超えたら」警告する (ちょうどは警告しない)。 */
export const WARN_RATIO = 0.7;

/**
 * 1 日の /register の試行の上限 (src/oauth/register.ts が数える)。認証なしで呼べる入口なので、
 * KV の書込み (1,000 回/日) のうち登録に使ってよい分をここで決める。残り 800 回を承認・token に残す。
 */
export const REGISTER_DAILY_CAP = 200;

/** 1 呼び出しで読む D1 の行数の上限側 (3 点確認と監査で 3〜5 行)。 */
export const READS_PER_CALL = 5;

export interface UsageFigures {
  /** Worker の requests の見積り (前日の監査の行数。回数の制限で止めた呼び出しなど、監査に無いものは入らない)。 */
  requests: number;
  d1RowsWritten: number;
  d1RowsRead: number;
  kvWrites: number;
  /** KV の list と delete の見積り (src/cron/daily.ts の KV_LISTS・KV_DELETES)。 */
  kvLists: number;
  kvDeletes: number;
  dbSizeBytes: number;
  /** 1 回の Cron で消しきれなかった、90 日を過ぎた監査ログの行数。 */
  purgeBacklog: number;
  /** 前日の /register の試行の回数 (上限 REGISTER_DAILY_CAP に近いと、濫用されている見込みが高い)。 */
  registerAttempts: number;
}

/**
 * 警告の文字列は `<key>:<値>/<上限>` (消し残りは `purge_backlog:<件数>`)。
 * 画面は key から日本語の名前を引き、数値はそのまま出す。
 */
export function warningsFor(u: UsageFigures): string[] {
  const checks: [string, number, number][] = [
    ["worker_requests", u.requests, FREE_LIMITS.workerRequests],
    ["d1_rows_written", u.d1RowsWritten, FREE_LIMITS.d1RowsWritten],
    ["d1_rows_read", u.d1RowsRead, FREE_LIMITS.d1RowsRead],
    ["kv_writes", u.kvWrites, FREE_LIMITS.kvWrites],
    ["kv_lists", u.kvLists, FREE_LIMITS.kvLists],
    ["kv_deletes", u.kvDeletes, FREE_LIMITS.kvDeletes],
    ["d1_size_bytes", u.dbSizeBytes, FREE_LIMITS.d1SizeBytes],
    ["register_attempts", u.registerAttempts, REGISTER_DAILY_CAP],
  ];
  const out = checks.filter(([, v, limit]) => v > limit * WARN_RATIO).map(([k, v, limit]) => `${k}:${v}/${limit}`);
  if (u.purgeBacklog > 0) out.push(`purge_backlog:${u.purgeBacklog}`);
  return out;
}

export const DAY_MS = 86_400_000;

/** 時刻 (ms) の UTC の日付 (YYYY-MM-DD)。 */
export function utcDay(ms: number): string {
  return new Date(ms).toISOString().slice(0, 10);
}

/** UTC の日付の 00:00 の時刻 (ms)。 */
export function dayStartMs(day: string): number {
  return Date.parse(`${day}T00:00:00.000Z`);
}

export function addDays(day: string, n: number): string {
  return utcDay(dayStartMs(day) + n * DAY_MS);
}
