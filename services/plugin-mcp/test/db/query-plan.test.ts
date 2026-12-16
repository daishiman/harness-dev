// T02 の受入条件: migration を空の D1 に当て、seed 相当の行を入れた後で、毎回の要求に乗る SELECT が索引を引くこと。
// 見るのは SQLite の EXPLAIN QUERY PLAN。表を頭から読む (SCAN) と、行が増えたときに D1 の読んだ行数 (無料枠の
// 500 万行/日) がそのまま増えるので、要の表 (users・plugins・grants・audit_log) は SEARCH で引くことを確かめる。
//
// SQL は試験に写さない。定数になっている文 (3 点確認・ログインの確認) はそのまま流し、関数の中で組む文
// (監査ログの一覧・自分のプラグイン) は D1 を包んで、本物が組んだ文と bind の値を捕まえてから計画を引く
// (写した SQL は、本物が変わってもずれに気づけない)。
import { env } from "cloudflare:workers";
import { beforeAll, describe, expect, it } from "vitest";
import { type AuditQuery, listAudit } from "../../src/api/admin.ts";
import { MY_PLUGIN_SQL, myPlugins } from "../../src/api/my.ts";
import { ALLOWLIST_SQL, VIEWER_SQL } from "../../src/auth/auth.ts";
import { ROWS_PER_AUDIT } from "../../src/cron/daily.ts";
import { CHECK_AND_AUDIT_SQL } from "../../src/domain/check-and-audit.ts";
import { SEED_ACCOUNTS, SEED_PUBLISHED, seedUserId } from "../../seed/accounts.ts";

const db = env.DB;
const DAY = 86_400_000;
/** 他の試験の行と混ざらない日付 (2098 年) と id の接頭辞。 */
const T0 = Date.parse("2098-03-01T00:00:00Z");
const DAYS = ["2098-03-01", "2098-03-02", "2098-03-03"];
const PREFIX = "qp-";
const AUDIT_ROWS = 300;

const uid = (email: string) => `${PREFIX}${seedUserId(email)}`;
const mail = (email: string) => `${PREFIX}${email.split("@")[0]}@example.test`;
const pid = (slug: string) => `${PREFIX}p-${slug}`;
/** 公開しているもの・権限が指すもの (非公開も含む) に、非公開を 2 つ足す (3 点確認の unpublished の経路も表に居るように)。 */
const SLUGS = [...new Set([...SEED_PUBLISHED, ...SEED_ACCOUNTS.flatMap((a) => a.grants), "unpublished-a", "unpublished-b"])];

async function seed(): Promise<void> {
  const stmts: D1PreparedStatement[] = [];
  for (const a of SEED_ACCOUNTS) {
    stmts.push(
      db
        .prepare("INSERT INTO users (id, email, name, org, status, role, created_at) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)")
        .bind(uid(a.email), mail(a.email), a.name, a.org, a.status, a.role, T0),
    );
  }
  for (const slug of SLUGS) {
    stmts.push(
      db
        .prepare("INSERT INTO plugins (id, slug, published, updated_at) VALUES (?1, ?2, ?3, ?4)")
        .bind(pid(slug), `${PREFIX}${slug}`, SEED_PUBLISHED.includes(slug) ? 1 : 0, T0),
    );
  }
  for (const a of SEED_ACCOUNTS) {
    for (const slug of a.grants) {
      stmts.push(
        db
          .prepare("INSERT INTO grants (user_id, plugin_id, granted_by, created_at) VALUES (?1, ?2, ?3, ?4)")
          .bind(uid(a.email), pid(slug), uid("admin@example.com"), T0),
      );
    }
  }
  await db.batch(stmts);

  // 監査ログ: 3 日に分けて、利用者とプラグインを順に回す。日の最初の id を day_marks に書く (Cron と同じ形)。
  const audit: D1PreparedStatement[] = [];
  for (let i = 0; i < AUDIT_ROWS; i += 1) {
    const a = SEED_ACCOUNTS[i % SEED_ACCOUNTS.length]!;
    const slug = SLUGS[i % SLUGS.length]!;
    const at = T0 + Math.floor((i * DAYS.length * DAY) / AUDIT_ROWS);
    audit.push(
      db
        .prepare(
          "INSERT INTO audit_log (at, event, user_id, plugin_id, method, allowed, reason, corr) VALUES (?1, 'mcp', ?2, ?3, 'tools/call', 1, NULL, NULL) RETURNING id",
        )
        .bind(at, uid(a.email), pid(slug)),
    );
  }
  const ids = (await db.batch(audit)).map((r) => (r.results[0] as { id: number }).id);
  await db.batch(
    DAYS.map((day, d) =>
      db.prepare("INSERT INTO day_marks (day, first_id) VALUES (?1, ?2)").bind(day, ids[(d * AUDIT_ROWS) / DAYS.length]!),
    ),
  );
}

/** EXPLAIN QUERY PLAN の detail 列 (1 行が 1 つの読み方)。 */
async function plan(sql: string, binds: unknown[]): Promise<string[]> {
  const res = await db
    .prepare(`EXPLAIN QUERY PLAN ${sql}`)
    .bind(...binds)
    .all<{ detail: string }>();
  return res.results.map((r) => r.detail);
}

/**
 * 表 (または別名) の読み方がすべて SEARCH で、索引か主キーを使うこと。
 * 1 行も出ないときも落とす (別名を書き違えると、何も確かめずに通ってしまうため)。
 */
function expectIndexed(details: string[], name: string, index?: string): void {
  const shown = details.join("\n");
  const hits = details.filter((d) => new RegExp(`^(SEARCH|SCAN) ${name}( |$)`).test(d));
  expect(hits, `${name} の行が計画に無い:\n${shown}`).not.toHaveLength(0);
  for (const h of hits) {
    expect(h, shown).toMatch(/^SEARCH \S+ USING (COVERING INDEX|INDEX|INTEGER PRIMARY KEY|PRIMARY KEY)\b/);
    if (index !== undefined) expect(h, shown).toContain(index);
  }
}

/** 並べ替えのための一時の B-tree を作らない (索引か rowid の順で読み終わる)。 */
function expectNoSort(details: string[]): void {
  expect(details.filter((d) => d.includes("TEMP B-TREE")), details.join("\n")).toEqual([]);
}

/** 関数が組んだ最後の SQL と bind の値を捕まえる (prepare→bind の 2 段だけを包み、実行は本物の D1 がする)。 */
function capturing(): { db: D1Database; last: () => { sql: string; binds: unknown[] } } {
  const seen: { sql: string; binds: unknown[] }[] = [];
  const wrapped = {
    prepare(sql: string) {
      const st = db.prepare(sql);
      return {
        bind: (...binds: unknown[]) => {
          seen.push({ sql, binds });
          return st.bind(...binds);
        },
      };
    },
  } as unknown as D1Database;
  return {
    db: wrapped,
    last: () => {
      const s = seen.at(-1);
      if (s === undefined) throw new Error("SQL を捕まえられませんでした");
      return s;
    },
  };
}

async function auditPlan(q: AuditQuery): Promise<{ details: string[]; rows: number }> {
  const c = capturing();
  const res = await listAudit(c.db, q);
  const { sql, binds } = c.last();
  return { details: await plan(sql, binds), rows: res.rows.length };
}

describe("D1 の索引 (T02)", () => {
  beforeAll(seed);

  it("3 点確認 (CHECK_AND_AUDIT_SQL) は users・plugins・grants を索引で 1 件ずつ引く", async () => {
    const member = SEED_ACCOUNTS.find((a) => a.grants.length > 0)!;
    const binds = [T0, "mcp", uid(member.email), `${PREFIX}${member.grants[0]}`, "tools/call", "corr-qp"];
    const details = await plan(CHECK_AND_AUDIT_SQL, binds);
    expectIndexed(details, "u", "sqlite_autoindex_users_1");
    expectIndexed(details, "p", "sqlite_autoindex_plugins_2");
    expectIndexed(details, "g", "PRIMARY KEY");
    // 計画を引いただけで、行は書いていない (EXPLAIN は文を実行しない)。
    const n = await db.prepare("SELECT COUNT(*) AS n FROM audit_log WHERE corr = 'corr-qp'").first<{ n: number }>();
    expect(n?.n).toBe(0);
  });

  it("ログインの許可リストの確認と、role の読み出しは email の UNIQUE 索引で引く", async () => {
    // lower(?1) は行によらない式なので、email の索引がそのまま使える。
    const email = mail("member@example.com");
    expectIndexed(await plan(ALLOWLIST_SQL, [email]), "users", "sqlite_autoindex_users_2");
    expectIndexed(await plan(VIEWER_SQL, [email]), "users", "sqlite_autoindex_users_2");
  });

  it("利用者で絞った監査ログは audit_log_user で引き、並べ替えをしない", async () => {
    const userId = uid("member@example.com");
    const first = await auditPlan({ limit: 20, userId });
    expectIndexed(first.details, "a", "audit_log_user");
    expectNoSort(first.details);
    expect(first.rows).toBeGreaterThan(0);

    // ページ送り (id < before) を足しても、同じ索引の範囲で読む。
    const next = await auditPlan({ limit: 20, userId, before: 1_000_000_000 });
    expectIndexed(next.details, "a", "audit_log_user");
    expectNoSort(next.details);
  });

  it("日付で絞った監査ログは day_marks で id の範囲に直し、主キーの範囲で引く", async () => {
    const r = await auditPlan({ limit: 50, day: DAYS[1]! });
    expectIndexed(r.details, "a", "INTEGER PRIMARY KEY");
    expectNoSort(r.details);
    expect(r.rows).toBe(50);
  });

  it("監査ログの一覧の結合 (利用者の名前・プラグインの slug) は主キーで引く", async () => {
    const r = await auditPlan({ limit: 20 });
    expectIndexed(r.details, "u", "sqlite_autoindex_users_1");
    expectIndexed(r.details, "p", "sqlite_autoindex_plugins_1");
    // 絞り込みが無いときは新しい順に rowid を読み、LIMIT で止まる (並べ替えは無い)。
    expectNoSort(r.details);
  });

  it("プラグインで絞った監査ログは、索引を足さずに新しい順に読む (書込みの予算を守るための選択)", async () => {
    // audit_log の索引は audit_log_user だけにしている。plugin_id にも索引を足すと、MCP を 1 回呼ぶたびに
    // D1 へ書く行が 2 行 (本体と audit_log_user) から 3 行になり、無料枠の書込み (10 万行/日) で受けられる
    // 呼び出しが 3 分の 2 に減る。この絞り込みは管理者が画面で選ぶときだけなので、読む行を払う側に寄せた。
    // 索引を足すとここが落ちる。そのときは src/cron/daily.ts の ROWS_PER_AUDIT と、無料枠の見積りも直すこと。
    const r = await auditPlan({ limit: 20, plugin: `${PREFIX}${SEED_PUBLISHED[0]}` });
    expect(r.details.filter((d) => /^(SEARCH|SCAN) a( |$)/.test(d))).toEqual(["SCAN a"]);
    expectIndexed(r.details, "plugins", "sqlite_autoindex_plugins_2");
    expectNoSort(r.details);
    expect(r.rows).toBeGreaterThan(0);
  });

  it("監査の 1 行で書く行の数 (ROWS_PER_AUDIT) は、audit_log の本体と索引の数に合う", async () => {
    // usage_daily の d1_rows_written と無料枠の警告は、この数を掛けて見積もる。索引を足し引きしたのに
    // 数を直し忘れると、見積りが黙って実際より少なく出る。
    const idx = await db
      .prepare("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'audit_log' ORDER BY name")
      .all<{ name: string }>();
    expect(idx.results.map((r) => r.name)).toEqual(["audit_log_user"]);
    expect(1 + idx.results.length).toBe(ROWS_PER_AUDIT);
  });

  it("自分のプラグインの一覧は grants の主キーの先頭 (user_id) で引く", async () => {
    const c = capturing();
    await myPlugins(c.db, uid("member@example.com"), "http://localhost:5173");
    const { sql, binds } = c.last();
    const details = await plan(sql, binds);
    expectIndexed(details, "g", "PRIMARY KEY");
    expectIndexed(details, "p", "sqlite_autoindex_plugins_1");
  });

  it("1 つのプラグインの使い方 (MY_PLUGIN_SQL) は、slug の UNIQUE 索引と grants の主キーで 1 件を引く", async () => {
    const member = SEED_ACCOUNTS.find((a) => a.grants.length > 0)!;
    const details = await plan(MY_PLUGIN_SQL, [uid(member.email), `${PREFIX}${member.grants[0]}`]);
    expectIndexed(details, "p", "sqlite_autoindex_plugins_2");
    expectIndexed(details, "g", "PRIMARY KEY");
    const hit = await db.prepare(MY_PLUGIN_SQL).bind(uid(member.email), `${PREFIX}${SEED_PUBLISHED.find((s) => member.grants.includes(s))}`).first();
    expect(hit).not.toBeNull();
  });
});
