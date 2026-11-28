// ローカルの D1 (wrangler の --local) に、試験用のアカウントと見本のデータを入れる。
//
//   pnpm db:seed          (pnpm setup:local の最後でも流れる)
//
// 流れ:
//   1. .dev.vars の BETTER_AUTH_SECRET を読む (値は表示しない)。Worker と同じ鍵で TOTP の鍵を暗号化するため。
//   2. メモリ上の SQLite に Better Auth を組み、本物の関数 (createUser・password の hash・symmetricEncrypt) で
//      user・account・twoFactor の行を作る。表の形を手で真似ないので、better-auth の版が変わっても崩れない。
//   3. その行と、アプリの表 (users・plugins・grants・audit_log・day_marks・usage_daily) の見本を SQL にし、
//      `wrangler d1 execute plugin-mcp --local --file` で流す。
//
// 何度流しても同じ状態になる (seed のアカウントを消してから入れ直す)。監査ログ・日付の印・稼働状況は
// 全部を見本で置き換える (ローカルだけの表なので)。--remote には流さない。

import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";
import { betterAuth } from "better-auth";
import { symmetricEncrypt } from "better-auth/crypto";
import { authOptions } from "../src/auth/options.ts";
import catalog from "../build/bundles/catalog.js";
import { READS_PER_CALL, addDays, dayStartMs, utcDay, warningsFor } from "../src/cron/limits.ts";
import { SEED_ACCOUNTS, SEED_PUBLISHED, seedUserId } from "./accounts.ts";
import type { SeedAccount } from "./accounts.ts";
import { base32OfPlainSecret } from "./otp.ts";

const root = path.join(import.meta.dirname, "..");
const HOUR = 3_600_000;
const DAY = 24 * HOUR;

// --- 1. Secret ---------------------------------------------------------------------------

function readDevVar(name: string): string | null {
  let text: string;
  try {
    text = readFileSync(path.join(root, ".dev.vars"), "utf8");
  } catch {
    return null;
  }
  for (const line of text.split(/\r?\n/)) {
    const m = /^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/.exec(line);
    if (m && m[1] === name) return m[2]!.replace(/^(["'])(.*)\1$/, "$2");
  }
  return null;
}

const secret = readDevVar("BETTER_AUTH_SECRET");
if (!secret || secret.startsWith("<")) {
  console.error(".dev.vars に BETTER_AUTH_SECRET がありません。先に `pnpm setup:local` を流してください。");
  process.exit(1);
}
if (readDevVar("ALLOW_PASSWORD_LOGIN") !== "true") {
  console.warn("注意: .dev.vars の ALLOW_PASSWORD_LOGIN が true ではないので、password でのログインは効きません。");
}

// --- 2. Better Auth の行をメモリ上で作る ----------------------------------------------------

/** SQL の値の書き方。文字列は ' を重ねて逃がす。 */
function lit(v: unknown): string {
  if (v === null || v === undefined) return "NULL";
  if (typeof v === "number" || typeof v === "bigint") return String(v);
  if (typeof v === "boolean") return v ? "1" : "0";
  if (typeof v === "string") return `'${v.replaceAll("'", "''")}'`;
  throw new Error(`seed: SQL に書けない値の型です (${typeof v})`);
}

function insertRows(table: string, rows: Record<string, unknown>[]): string[] {
  return rows.map((r) => {
    const cols = Object.keys(r);
    return `INSERT INTO "${table}" (${cols.map((c) => `"${c}"`).join(", ")}) VALUES (${cols.map((c) => lit(r[c])).join(", ")});`;
  });
}

async function buildAuthRows(accounts: SeedAccount[]): Promise<string[]> {
  const mem = new DatabaseSync(":memory:");
  mem.exec(readFileSync(path.join(root, "migrations", "0002_better_auth.sql"), "utf8"));
  const auth = betterAuth(
    authOptions({
      database: mem,
      secret: secret!,
      baseURL: "http://localhost:5173",
      allowPassword: true,
      isAllowed: async () => true,
      markMfa: async () => {},
    }),
  );
  const ctx = await auth.$context;

  for (const a of accounts) {
    if (a.password === null) continue;
    const user = await ctx.internalAdapter.createUser(
      { email: a.email, name: a.email.split("@")[0]!, emailVerified: true },
      { method: "email-password" },
    );
    await ctx.internalAdapter.linkAccount({
      userId: user.id,
      providerId: "credential",
      accountId: user.id,
      password: await ctx.password.hash(a.password),
    });
    if (a.totpPlain !== null) {
      // two-factor の enable と同じ形: 平文の鍵と backup code (空) を、同じ secret で暗号化して持つ。
      await ctx.adapter.create({
        model: "twoFactor",
        data: {
          secret: await symmetricEncrypt({ key: ctx.secretConfig, data: a.totpPlain }),
          backupCodes: await symmetricEncrypt({ key: ctx.secretConfig, data: "[]" }),
          userId: user.id,
          verified: true,
        },
      });
      await ctx.internalAdapter.updateUser(user.id, { twoFactorEnabled: true });
    }
  }

  const dump = (table: string) => mem.prepare(`SELECT * FROM "${table}"`).all() as Record<string, unknown>[];
  const out = [...insertRows("user", dump("user")), ...insertRows("account", dump("account")), ...insertRows("twoFactor", dump("twoFactor"))];
  mem.close();
  return out;
}

// --- 3. アプリの表の見本 -------------------------------------------------------------------

/** 何度流しても同じ並びになる乱数 (mulberry32)。 */
function rng(seed: number) {
  let s = seed >>> 0;
  const next = () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return {
    next,
    int: (lo: number, hi: number) => lo + Math.floor(next() * (hi - lo + 1)),
    pick: <T>(xs: readonly T[]): T => xs[Math.floor(next() * xs.length)]!,
    hex: (n: number) => Array.from({ length: n }, () => Math.floor(next() * 16).toString(16)).join(""),
  };
}

interface AuditEvent {
  at: number;
  event: "mcp" | "authorize" | "token" | "register" | "admin";
  user: string | null;
  plugin: string | null;
  method: string;
  allowed: boolean;
  reason: string | null;
  corr: string | null;
  actor: string | null;
}

const TOOLS = ["initialize", "tools/list", "tools/call:get_skill", "tools/call:get_reference", "tools/call:get_skill", "tools/call:run_script"];

function buildAudit(now: number): AuditEvent[] {
  const r = rng(20261126);
  const ev: AuditEvent[] = [];
  const admin = seedUserId("admin@example.com");
  const userOf = (name: string) => seedUserId(`${name}@example.com`);
  const at = (daysAgo: number, hour: number) => now - daysAgo * DAY - hour * HOUR - r.int(0, 59) * 60_000;
  const adminOp = (t: number, method: string, user: string | null, plugin: string | null, corr: string, reason: string | null = null) =>
    ev.push({ at: t, event: "admin", user, plugin, method, allowed: true, reason, corr, actor: admin });

  // 10 日前: 許可リストに入れ、権限をまとめて付ける (1 回の一括操作は同じ corr)。
  {
    const t = at(10, 2);
    const corr = r.hex(16);
    for (const a of SEED_ACCOUNTS) if (a.email !== "admin@example.com") adminOp(t, "user.add", seedUserId(a.email), null, corr);
    const bulk = r.hex(16);
    for (const a of SEED_ACCOUNTS) for (const slug of a.grants) adminOp(t + 60_000, "grant", seedUserId(a.email), slug, bulk);
    // 6 日前に取り消す分 (いまの grants には無い)。
    adminOp(t + 60_000, "grant", userOf("writer"), "slide-report-generator", bulk);
  }
  // 公開の切替・取消・停止・確認コードの再設定の記録 (画面の監査ログで種類を見比べられるように)。
  adminOp(at(8, 3), "publish", null, "skill-intake", r.hex(16));
  adminOp(at(7, 5), "unpublish", null, "flyer-studio", r.hex(16));
  adminOp(at(6, 4), "revoke", userOf("writer"), "slide-report-generator", r.hex(16));
  adminOp(at(4, 6), "user.suspend", userOf("suspended"), null, r.hex(16));
  adminOp(at(3, 2), "totp.reset", userOf("newbie"), null, r.hex(16));
  // 名前と所属の変更 (監査には値を書かず、「誰の行を変えたか」だけが残る)。
  adminOp(at(2, 5), "user.profile", userOf("writer"), null, r.hex(16));

  // 毎日の利用。member と admin は MCP を使い、token を更新する。
  const memberPlugins = ["harness-creator", "system-spec-harness", "slide-report-generator", "prompt-creator", "dev-graph"];
  for (let d = 9; d >= 0; d--) {
    const sessions: [string, readonly string[], number][] = [
      [userOf("member"), memberPlugins, r.int(2, 3)],
      [admin, ["harness-creator", "system-spec-harness"], r.int(1, 2)],
    ];
    if (d >= 5) sessions.push([userOf("suspended"), ["harness-creator"], 1]);
    for (const [user, plugins, count] of sessions) {
      for (let s = 0; s < count; s++) {
        const plugin = r.pick(plugins);
        const corr = r.hex(12);
        let t = at(d, r.int(1, 20));
        if (d === 9 && s === 0) {
          // 最初の接続: 承認の画面 → 承認 → token の初回の発行。
          ev.push({ at: t, event: "authorize", user, plugin, method: "view", allowed: true, reason: null, corr: null, actor: null });
          ev.push({ at: t + 20_000, event: "authorize", user, plugin, method: "approve", allowed: true, reason: null, corr: null, actor: null });
          ev.push({ at: t + 25_000, event: "token", user, plugin, method: "authorization_code", allowed: true, reason: null, corr, actor: null });
        } else {
          ev.push({ at: t, event: "token", user, plugin, method: "refresh_token", allowed: true, reason: null, corr, actor: null });
        }
        for (const method of TOOLS.slice(0, r.int(3, TOOLS.length))) {
          t += r.int(5, 90) * 1000;
          ev.push({ at: t, event: "mcp", user, plugin, method, allowed: true, reason: null, corr, actor: null });
        }
      }
    }
    // 拒否の見本: 非公開 (権限はある)・権限が無い・停止中・回数の上限。
    if (d % 3 === 0) {
      ev.push({ at: at(d, 9), event: "mcp", user: userOf("member"), plugin: "flyer-studio", method: "tools/call:get_skill", allowed: false, reason: "unpublished", corr: r.hex(12), actor: null });
    }
    if (d % 4 === 1) {
      ev.push({ at: at(d, 11), event: "mcp", user: userOf("nogrant"), plugin: "harness-creator", method: "initialize", allowed: false, reason: "no_grant", corr: r.hex(12), actor: null });
    }
    if (d < 4) {
      ev.push({ at: at(d, 7), event: "mcp", user: userOf("suspended"), plugin: "harness-creator", method: "tools/call:get_skill", allowed: false, reason: "suspended", corr: r.hex(12), actor: null });
    }
    if (d === 2) {
      ev.push({ at: at(d, 13), event: "mcp", user: userOf("member"), plugin: "dev-graph", method: "tools/call:run_script", allowed: false, reason: "rate_limited", corr: r.hex(12), actor: null });
    }
    // client の登録 (認証の前なので利用者もプラグインも無い)。
    for (let k = 0; k < r.int(1, 2); k++) {
      const rejected = d === 5 && k === 0;
      ev.push({ at: at(d, r.int(1, 22)), event: "register", user: null, plugin: null, method: "register", allowed: !rejected, reason: rejected ? "rejected" : null, corr: null, actor: null });
    }
  }
  // 監査ログを手で消した記録 (この行は画面から消せない)。
  adminOp(at(1, 1), "audit.delete", null, null, r.hex(16), "deleted:12");

  // 時刻の順に並べ、未来の時刻を作らない (id は時刻と同じ順に増える)。
  return ev.filter((e) => e.at < now - 60_000).sort((a, b) => a.at - b.at);
}

/** appSql の先頭に置く「前の seed を消す」文の数。 */
const CLEANUP = 9;

function appSql(now: number): string[] {
  const out: string[] = [];
  const emails = SEED_ACCOUNTS.map((a) => lit(a.email)).join(", ");
  const admin = seedUserId("admin@example.com");

  // 前の seed の分を消す (Better Auth の子の表は "user" の cascade でも消えるが、順に書いておく)。
  const authIds = `SELECT id FROM "user" WHERE email IN (${emails})`;
  out.push(
    `DELETE FROM "session" WHERE userId IN (${authIds});`,
    `DELETE FROM "account" WHERE userId IN (${authIds});`,
    `DELETE FROM "twoFactor" WHERE userId IN (${authIds});`,
    `DELETE FROM "user" WHERE email IN (${emails});`,
    `DELETE FROM grants WHERE user_id IN (SELECT id FROM users WHERE email IN (${emails}));`,
    `DELETE FROM users WHERE email IN (${emails});`,
    "DELETE FROM audit_log;",
    "DELETE FROM day_marks;",
    "DELETE FROM usage_daily;",
  );
  if (out.length !== CLEANUP) throw new Error("seed: 消す文の数が CLEANUP と合いません");

  // 許可リスト。
  const created = now - 10 * DAY - 3 * HOUR;
  for (const a of SEED_ACCOUNTS) {
    out.push(
      `INSERT INTO users (id, email, name, org, status, role, created_at) VALUES (${lit(seedUserId(a.email))}, ${lit(a.email)}, ${lit(a.name)}, ${lit(a.org)}, ${lit(a.status)}, ${lit(a.role)}, ${created});`,
    );
  }

  // プラグイン (catalog の 23 件すべて)。公開は一部だけ。
  for (const p of catalog.plugins) {
    const published = SEED_PUBLISHED.includes(p.slug) ? 1 : 0;
    out.push(
      `INSERT INTO plugins (id, slug, published, updated_at) VALUES (${lit(`p-${p.slug}`)}, ${lit(p.slug)}, ${published}, ${created}) ON CONFLICT(slug) DO UPDATE SET published = excluded.published, updated_at = excluded.updated_at;`,
    );
  }

  // 権限。plugin の id は slug から引く (前からある行の id に合わせる)。
  for (const a of SEED_ACCOUNTS) {
    for (const slug of a.grants) {
      out.push(
        `INSERT INTO grants (user_id, plugin_id, granted_by, created_at) SELECT ${lit(seedUserId(a.email))}, id, ${lit(admin)}, ${created + 60_000} FROM plugins WHERE slug = ${lit(slug)};`,
      );
    }
  }

  // 監査ログと日付の印。
  const audit = buildAudit(now);
  const firstIdOfDay = new Map<string, number>();
  audit.forEach((e, i) => {
    const id = i + 1;
    const day = utcDay(e.at);
    if (!firstIdOfDay.has(day)) firstIdOfDay.set(day, id);
    const pluginId = e.plugin === null ? "NULL" : `(SELECT id FROM plugins WHERE slug = ${lit(e.plugin)})`;
    out.push(
      `INSERT INTO audit_log (id, at, event, user_id, plugin_id, method, allowed, reason, corr, actor) VALUES (${id}, ${e.at}, ${lit(e.event)}, ${lit(e.user)}, ${pluginId}, ${lit(e.method)}, ${e.allowed ? 1 : 0}, ${lit(e.reason)}, ${lit(e.corr)}, ${lit(e.actor)});`,
    );
  });
  for (const [day, id] of firstIdOfDay) out.push(`INSERT INTO day_marks (day, first_id) VALUES (${lit(day)}, ${id});`);

  // 稼働状況 (前日から 14 日分)。前日の行だけ、KV の書込みと client の登録の試行が 7 割を超えた見本にする。
  const r = rng(14);
  const today = utcDay(now);
  for (let k = 1; k <= 14; k++) {
    const day = addDays(today, -k);
    const calls = r.int(380, 1650);
    const denied = Math.round(calls * (r.int(1, 6) / 100));
    const latest = k === 1;
    const fig = {
      requests: calls,
      d1RowsWritten: calls + denied + r.int(20, 80),
      d1RowsRead: calls * READS_PER_CALL,
      kvWrites: latest ? 742 : r.int(90, 360),
      // 接続の一覧・切断と拒否した token の掃除の見積り (src/cron/daily.ts の KV_LISTS・KV_DELETES)。乱数の列は変えない。
      kvLists: Math.round(calls / 100),
      kvDeletes: Math.round(denied / 4),
      dbSizeBytes: Math.round((2.6 - k * 0.03) * 1024 * 1024),
      purgeBacklog: 0,
      registerAttempts: latest ? 152 : r.int(1, 12),
    };
    out.push(
      `INSERT INTO usage_daily (day, calls, denied, d1_rows_written, db_size_bytes, kv_writes_est, purge_backlog, warnings, computed_at) VALUES (${lit(day)}, ${calls}, ${denied}, ${fig.d1RowsWritten}, ${fig.dbSizeBytes}, ${fig.kvWrites}, ${fig.purgeBacklog}, ${lit(JSON.stringify(warningsFor(fig)))}, ${dayStartMs(addDays(day, 1)) + 5 * 60_000});`,
    );
  }
  return out;
}

// --- 4. 流す ---------------------------------------------------------------------------

const now = Date.now();
const app = appSql(now);
// 消す文 (先頭の CLEANUP 件) → Better Auth の行 → アプリの表の行、の順に流す。
const statements = [...app.slice(0, CLEANUP), ...(await buildAuthRows(SEED_ACCOUNTS)), ...app.slice(CLEANUP)];

const dir = mkdtempSync(path.join(tmpdir(), "plugin-mcp-seed-"));
try {
  const file = path.join(dir, "seed.sql");
  writeFileSync(file, `${statements.join("\n")}\n`, { mode: 0o600 });
  execFileSync("pnpm", ["exec", "wrangler", "d1", "execute", "plugin-mcp", "--local", "--yes", "--file", file], {
    cwd: root,
    stdio: ["ignore", "ignore", "inherit"],
  });
} finally {
  rmSync(dir, { recursive: true, force: true });
}

console.log(`ローカルの D1 に seed を入れました (${statements.length} 文)。監査ログ・日付の印・稼働状況は見本で置き換えました。`);
console.log("");
console.log("ログイン: http://localhost:5173/  (確認コードは `pnpm totp <email>` で出す)");
console.log("");
for (const a of SEED_ACCOUNTS) {
  if (a.password === null) continue;
  const totp = a.totpPlain === null ? "未登録 (初回に登録)" : `認証アプリの鍵 ${base32OfPlainSecret(a.totpPlain)}`;
  console.log(`  ${a.email.padEnd(24)} password: ${a.password.padEnd(22)} ${a.status === "suspended" ? "[停止中] " : ""}${totp}`);
  console.log(`  ${"".padEnd(24)} └ ${a.purpose}`);
}
const listed = SEED_ACCOUNTS.filter((a) => a.password === null).map((a) => a.email);
console.log("");
console.log(`  許可リストだけ (未ログイン): ${listed.join(", ")}`);
