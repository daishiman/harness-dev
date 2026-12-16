// 管理の 6 操作と周辺の読み書きを、D1 に対して直接確かめる (HTTP の検査は http.test.ts)。
import { env } from "cloudflare:workers";
import { describe, expect, it } from "vitest";
import {
  type Actor,
  ApiError,
  MAX_BULK,
  addUser,
  bulkGrants,
  deleteAudit,
  deleteUser,
  grantsView,
  listAudit,
  listUsage,
  resetTotp,
  setPublished,
  setUserProfile,
  setUserStatus,
} from "../../src/api/admin.ts";
import { myPlugins } from "../../src/api/my.ts";
import catalog from "../../build/bundles/catalog.js";
import { auditCount, seedAccess, testEnv } from "../mcp/helpers.ts";
import { seedUser, uniqueEmail } from "./helpers.ts";

const db = env.DB;
const SLUGS = catalog.plugins.map((p) => p.slug);
const [S1, S2, S3] = SLUGS as [string, string, string];

function actor(tag = "admin-x"): Actor {
  return { actor: tag, corr: crypto.randomUUID().slice(0, 8), at: Date.now() };
}

async function codeOf(p: Promise<unknown>): Promise<string> {
  try {
    await p;
  } catch (e) {
    if (e instanceof ApiError) return `${e.status}:${e.code}`;
    throw e;
  }
  return "ok";
}

async function grantRows(userId: string): Promise<string[]> {
  const r = await db
    .prepare("SELECT p.slug FROM grants g JOIN plugins p ON p.id = g.plugin_id WHERE g.user_id = ?1 ORDER BY p.slug")
    .bind(userId)
    .all<{ slug: string }>();
  return r.results.map((x) => x.slug);
}

async function auditFor(corr: string) {
  const r = await db
    .prepare("SELECT event, user_id, plugin_id, method, allowed, actor FROM audit_log WHERE corr = ?1 ORDER BY id")
    .bind(corr)
    .all<{ event: string; user_id: string | null; plugin_id: string | null; method: string; allowed: number; actor: string }>();
  return r.results;
}

const P = { name: "青木 葵", org: "開発部" };
const person = (email: string) => ({ email, ...P });

describe("利用者の追加 (addUser)", () => {
  it("email を小文字にして member で入れ、名前と所属も持ち、監査に 1 行残す", async () => {
    const a = actor();
    const raw = `  Mixed.${crypto.randomUUID().slice(0, 6)}@Example.TEST `;
    const u = await addUser(db, { email: raw, name: "  青木\u3000\u3000葵 ", org: " 開発部  基盤チーム" }, a);
    expect(u.email).toBe(raw.trim().toLowerCase());
    // 前後の空白を落とし、続く空白 (全角を含む) を 1 つにする
    expect(u).toMatchObject({ name: "青木 葵", org: "開発部 基盤チーム" });
    const row = await db.prepare("SELECT role, status, name, org FROM users WHERE id = ?1").bind(u.id).first();
    expect(row).toEqual({ role: "member", status: "active", name: "青木 葵", org: "開発部 基盤チーム" });
    expect(await auditFor(a.corr)).toEqual([
      { event: "admin", user_id: u.id, plugin_id: null, method: "user.add", allowed: 1, actor: "admin-x" },
    ]);
  });

  it("同じ email (大文字小文字違いを含む) は 409 で、監査も増えない", async () => {
    const email = uniqueEmail("dup");
    await addUser(db, person(email), actor());
    const before = await auditCount(db);
    expect(await codeOf(addUser(db, person(email.toUpperCase()), actor()))).toBe("409:exists");
    expect(await auditCount(db)).toBe(before);
  });

  it("形の合わない email は 400", async () => {
    for (const bad of ["no-at", "a@b", "a b@example.test", `${"x".repeat(250)}@example.test`]) {
      expect(await codeOf(addUser(db, person(bad), actor()))).toBe("400:invalid_email");
    }
  });

  it("名前と所属は必須で、長すぎる値と制御文字は 400。どれも行を作らない", async () => {
    const cases: [{ name: string; org: string }, string][] = [
      [{ name: " \u3000 ", org: "開発部" }, "400:invalid_name"],
      [{ name: "あ".repeat(61), org: "開発部" }, "400:invalid_name"],
      [{ name: "青木\n葵", org: "開発部" }, "400:invalid_name"],
      [{ name: "青木 葵", org: "" }, "400:invalid_org"],
      [{ name: "青木 葵", org: "部".repeat(81) }, "400:invalid_org"],
    ];
    const before = await auditCount(db);
    for (const [p, code] of cases) {
      const email = uniqueEmail("bad-profile");
      expect(await codeOf(addUser(db, { email, ...p }, actor()))).toBe(code);
      expect(await db.prepare("SELECT 1 FROM users WHERE email = ?1").bind(email).first()).toBeNull();
    }
    expect(await auditCount(db)).toBe(before);
    // 上限ちょうどは通る (文字数は UTF-16 の長さでなく、文字の数で数える)
    const ok = await addUser(db, { email: uniqueEmail("edge"), name: "𠮷".repeat(60), org: "部".repeat(80) }, actor());
    expect([...ok.name].length).toBe(60);
  });
});

describe("名前と所属の変更 (setUserProfile)", () => {
  it("変わるときだけ書き、監査には値を書かずに 1 行残す", async () => {
    const u = await addUser(db, person(uniqueEmail("profile")), actor());
    const a = actor();
    expect(await setUserProfile(db, u.id, { name: "青木 葵", org: "企画部" }, a)).toEqual({
      changed: true,
      name: "青木 葵",
      org: "企画部",
    });
    const rows = await db
      .prepare("SELECT event, user_id, plugin_id, method, reason FROM audit_log WHERE corr = ?1")
      .bind(a.corr)
      .all();
    expect(rows.results).toEqual([{ event: "admin", user_id: u.id, plugin_id: null, method: "user.profile", reason: null }]);

    // 同じ値をもう一度送っても、何も変わらず監査も増えない
    const before = await auditCount(db);
    expect((await setUserProfile(db, u.id, { name: " 青木 葵", org: "企画部 " }, actor())).changed).toBe(false);
    expect(await auditCount(db)).toBe(before);
  });

  it("名前の無い前からの行 (NULL) にも書ける。管理者の行も直せる", async () => {
    const admin = await seedUser(testEnv(), { role: "admin", signedUp: false });
    expect((await db.prepare("SELECT name, org FROM users WHERE id = ?1").bind(admin.appUserId).first())).toEqual({
      name: null,
      org: null,
    });
    expect((await setUserProfile(db, admin.appUserId, P, actor())).changed).toBe(true);
    const view = await grantsView(db);
    expect(view.users.find((x) => x.id === admin.appUserId)).toMatchObject({ name: P.name, org: P.org });
  });

  it("居ない人は 404、形の合わない値は 400", async () => {
    expect(await codeOf(setUserProfile(db, "no-such-user", P, actor()))).toBe("404:not_found");
    const u = await addUser(db, person(uniqueEmail("profile-bad")), actor());
    expect(await codeOf(setUserProfile(db, u.id, { name: "", org: "開発部" }, actor()))).toBe("400:invalid_name");
  });
});

describe("権限の一括操作 (bulkGrants)", () => {
  it("付与と取消を 1 回で行い、実際に変わった組だけを返して監査する", async () => {
    const u1 = await seedUser(testEnv(), { signedUp: false });
    const u2 = await seedUser(testEnv(), { signedUp: false });
    await seedAccess(db, { users: [], plugins: [{ slug: S3, published: 1 }], grants: [{ userId: u2.appUserId, slug: S3 }] });

    const a = actor();
    const r = await bulkGrants(
      db,
      {
        grant: [
          { userId: u1.appUserId, slug: S1 },
          { userId: u1.appUserId, slug: S1 }, // 重複は 1 つにまとめる
          { userId: u2.appUserId, slug: S2 },
        ],
        revoke: [
          { userId: u2.appUserId, slug: S3 },
          { userId: u1.appUserId, slug: S3 }, // もともと無い組は変化ではない
        ],
      },
      a,
    );
    expect(r.granted).toEqual(
      expect.arrayContaining([
        { userId: u1.appUserId, slug: S1 },
        { userId: u2.appUserId, slug: S2 },
      ]),
    );
    expect(r.granted).toHaveLength(2);
    expect(r.revoked).toEqual([{ userId: u2.appUserId, slug: S3 }]);
    expect(await grantRows(u1.appUserId)).toEqual([S1].sort());
    expect(await grantRows(u2.appUserId)).toEqual([S2]);

    const rows = await auditFor(a.corr);
    expect(rows.map((x) => x.method).sort()).toEqual(["grant", "grant", "revoke"]);
    expect(rows.every((x) => x.event === "admin" && x.actor === "admin-x" && x.allowed === 1)).toBe(true);

    // プラグインの行は付与のために作られるが、公開の状態は変えない (既定は非公開)。
    const p = await db.prepare("SELECT published FROM plugins WHERE slug = ?1").bind(S1).first<{ published: number }>();
    expect(p).not.toBeNull();
  });

  it("同じ操作をもう一度送っても何も変わらず、監査も増えない (冪等)", async () => {
    const u = await seedUser(testEnv(), { signedUp: false });
    const input = { grant: [{ userId: u.appUserId, slug: S1 }], revoke: [] };
    await bulkGrants(db, input, actor());
    const before = await auditCount(db);
    const again = await bulkGrants(db, input, actor());
    expect(again).toEqual({ granted: [], revoked: [] });
    expect(await auditCount(db)).toBe(before);
  });

  it("逆の操作を送ると元に戻る (UI の「元に戻す」)", async () => {
    const u = await seedUser(testEnv(), { signedUp: false });
    await seedAccess(db, { users: [], plugins: [{ slug: S2, published: 0 }], grants: [{ userId: u.appUserId, slug: S2 }] });
    const before = await grantRows(u.appUserId);
    const r = await bulkGrants(
      db,
      { grant: [{ userId: u.appUserId, slug: S1 }], revoke: [{ userId: u.appUserId, slug: S2 }] },
      actor(),
    );
    await bulkGrants(db, { grant: r.revoked, revoke: r.granted }, actor());
    expect(await grantRows(u.appUserId)).toEqual(before);
  });

  it("途中の文が失敗したら、付与・取消・監査・プラグインの行のすべてが戻る", async () => {
    const u = await seedUser(testEnv(), { signedUp: false });
    await seedAccess(db, { users: [], plugins: [{ slug: S1, published: 1 }], grants: [{ userId: u.appUserId, slug: S1 }] });
    const boom = SLUGS.find((s) => s !== S1)!;
    await db.prepare("DELETE FROM plugins WHERE slug = ?1 AND NOT EXISTS (SELECT 1 FROM grants WHERE plugin_id = plugins.id)").bind(boom).run();
    await db
      .prepare(
        `CREATE TRIGGER IF NOT EXISTS boom_grant BEFORE INSERT ON grants WHEN NEW.plugin_id = 'p-${boom}'
         BEGIN SELECT RAISE(ABORT, 'boom'); END`,
      )
      .run();
    try {
      const audits = await auditCount(db);
      const pluginRows = await db.prepare("SELECT COUNT(*) AS n FROM plugins").first<{ n: number }>();
      await expect(
        bulkGrants(
          db,
          {
            grant: [{ userId: u.appUserId, slug: boom }],
            revoke: [{ userId: u.appUserId, slug: S1 }],
          },
          actor(),
        ),
      ).rejects.toThrow(/boom/);
      expect(await grantRows(u.appUserId)).toEqual([S1]);
      expect(await auditCount(db)).toBe(audits);
      expect(await db.prepare("SELECT COUNT(*) AS n FROM plugins").first<{ n: number }>()).toEqual(pluginRows);
    } finally {
      await db.prepare("DROP TRIGGER IF EXISTS boom_grant").run();
    }
  });

  it("一覧に無いプラグイン・付与と取消の両方にある組・知らない利用者・件数の超過は 400 で、何も書かない", async () => {
    const u = await seedUser(testEnv(), { signedUp: false });
    const before = await auditCount(db);
    expect(await codeOf(bulkGrants(db, { grant: [{ userId: u.appUserId, slug: "no-such-plugin" }], revoke: [] }, actor()))).toBe(
      "400:unknown_plugin",
    );
    const p = { userId: u.appUserId, slug: S1 };
    expect(await codeOf(bulkGrants(db, { grant: [p], revoke: [p] }, actor()))).toBe("400:conflict");
    expect(await codeOf(bulkGrants(db, { grant: [{ userId: "u-nobody", slug: S1 }], revoke: [] }, actor()))).toBe(
      "400:unknown_user",
    );
    const many = Array.from({ length: MAX_BULK + 1 }, (_, i) => ({ userId: `u-${i}`, slug: S1 }));
    expect(await codeOf(bulkGrants(db, { grant: many, revoke: [] }, actor()))).toBe("400:too_many");
    expect(await auditCount(db)).toBe(before);
  });

  it("上限に近い件数 (約 2,000 組) でも 1 回の batch で通る (文の数は件数によらず 6)", async () => {
    const users = Math.floor(MAX_BULK / SLUGS.length);
    const ids = Array.from({ length: users }, () => `u-bulk-${crypto.randomUUID().slice(0, 10)}`);
    // 試験の準備も 1 文で入れる (D1 Free の「1 回の呼び出しで 50 クエリ」に合わせる)。
    await db
      .prepare(
        "INSERT INTO users (id, email, status, role, created_at) SELECT value, value || '@example.test', 'active', 'member', 1 FROM json_each(?1)",
      )
      .bind(JSON.stringify(ids))
      .run();
    const pairs = ids.flatMap((userId) => SLUGS.map((slug) => ({ userId, slug })));
    expect(pairs.length).toBeGreaterThan(1900);
    const r = await bulkGrants(db, { grant: pairs, revoke: [] }, actor());
    expect(r.granted).toHaveLength(pairs.length);
    const back = await bulkGrants(db, { grant: [], revoke: pairs }, actor());
    expect(back.revoked).toHaveLength(pairs.length);
  });
});

describe("公開・非公開 (setPublished)", () => {
  it("状態が変わるときだけ監査し、行が無いプラグインの非公開は変化ではない", async () => {
    const slug = SLUGS.at(-1)!;
    await db.prepare("DELETE FROM plugins WHERE slug = ?1").bind(slug).run();
    const before = await auditCount(db);
    expect(await setPublished(db, slug, false, actor())).toEqual({ changed: false });
    expect(await auditCount(db)).toBe(before);

    const a = actor();
    expect(await setPublished(db, slug, true, a)).toEqual({ changed: true });
    expect((await auditFor(a.corr)).map((x) => [x.method, x.plugin_id])).toEqual([["publish", `p-${slug}`]]);
    expect(await setPublished(db, slug, true, actor())).toEqual({ changed: false });

    const b = actor();
    expect(await setPublished(db, slug, false, b)).toEqual({ changed: true });
    expect((await auditFor(b.corr)).map((x) => x.method)).toEqual(["unpublish"]);
    const row = await db.prepare("SELECT published FROM plugins WHERE slug = ?1").bind(slug).first();
    expect(row).toEqual({ published: 0 });
  });

  it("一覧に無いプラグインは 404", async () => {
    expect(await codeOf(setPublished(db, "no-such-plugin", true, actor()))).toBe("404:unknown_plugin");
  });
});

describe("利用者の削除・停止・TOTP のやり直し", () => {
  it("削除すると権限と Better Auth の user (session・account) も消え、監査は残る", async () => {
    const e = testEnv();
    const u = await seedUser(e);
    await seedAccess(db, { users: [], plugins: [{ slug: S1, published: 1 }], grants: [{ userId: u.appUserId, slug: S1 }] });
    const a = actor();
    await deleteUser(db, u.appUserId, a);
    expect(await db.prepare("SELECT 1 FROM users WHERE id = ?1").bind(u.appUserId).first()).toBeNull();
    expect(await grantRows(u.appUserId)).toEqual([]);
    expect(await db.prepare('SELECT 1 FROM "user" WHERE id = ?1').bind(u.authUserId).first()).toBeNull();
    expect(await db.prepare('SELECT 1 FROM "account" WHERE userId = ?1').bind(u.authUserId).first()).toBeNull();
    expect((await auditFor(a.corr)).map((x) => [x.method, x.user_id])).toEqual([["user.delete", u.appUserId]]);
    expect(await codeOf(deleteUser(db, u.appUserId, actor()))).toBe("404:not_found");
  });

  it("管理者の行は削除・停止・TOTP のやり直しのどれでも変えない (409)", async () => {
    const admin = await seedUser(testEnv(), { role: "admin", signedUp: false });
    expect(await codeOf(deleteUser(db, admin.appUserId, actor()))).toBe("409:admin_target");
    expect(await codeOf(setUserStatus(db, admin.appUserId, "suspended", actor()))).toBe("409:admin_target");
    expect(await codeOf(resetTotp(db, admin.appUserId, actor()))).toBe("409:admin_target");
    expect(await db.prepare("SELECT status FROM users WHERE id = ?1").bind(admin.appUserId).first()).toEqual({
      status: "active",
    });
  });

  it("停止は session を消し、同じ状態への変更は変化ではない", async () => {
    const e = testEnv();
    const u = await seedUser(e);
    const now = new Date().toISOString();
    await db
      .prepare('INSERT INTO "session" (id, expiresAt, token, createdAt, updatedAt, userId) VALUES (?1, ?2, ?3, ?4, ?4, ?5)')
      .bind(`s-${u.appUserId}`, new Date(Date.now() + 3_600_000).toISOString(), `t-${u.appUserId}`, now, u.authUserId)
      .run();
    const sessions = () => db.prepare('SELECT COUNT(*) AS n FROM "session" WHERE userId = ?1').bind(u.authUserId).first<{ n: number }>();
    expect((await sessions())?.n).toBe(1);

    const a = actor();
    expect(await setUserStatus(db, u.appUserId, "suspended", a)).toEqual({ changed: true });
    expect((await sessions())?.n).toBe(0);
    expect((await auditFor(a.corr)).map((x) => x.method)).toEqual(["user.suspend"]);
    expect(await setUserStatus(db, u.appUserId, "suspended", actor())).toEqual({ changed: false });

    const b = actor();
    expect(await setUserStatus(db, u.appUserId, "active", b)).toEqual({ changed: true });
    expect((await auditFor(b.corr)).map((x) => x.method)).toEqual(["user.resume"]);
  });

  it("TOTP のやり直しは登録と session を消す。まだログインしていない人には何もしない", async () => {
    const e = testEnv();
    const u = await seedUser(e);
    await db
      .prepare('INSERT INTO "twoFactor" (id, secret, backupCodes, userId, verified) VALUES (?1, ?2, ?3, ?4, 1)')
      .bind(`tf-${u.appUserId}`, "x", "y", u.authUserId)
      .run();
    await db.prepare('UPDATE "user" SET twoFactorEnabled = 1 WHERE id = ?1').bind(u.authUserId).run();
    const a = actor();
    expect(await resetTotp(db, u.appUserId, a)).toEqual({ reset: true });
    expect(await db.prepare('SELECT 1 FROM "twoFactor" WHERE userId = ?1').bind(u.authUserId).first()).toBeNull();
    expect(await db.prepare('SELECT twoFactorEnabled AS t FROM "user" WHERE id = ?1').bind(u.authUserId).first()).toEqual({ t: 0 });
    expect((await auditFor(a.corr)).map((x) => x.method)).toEqual(["totp.reset"]);

    const fresh = await seedUser(e, { signedUp: false });
    const b = actor();
    expect(await resetTotp(db, fresh.appUserId, b)).toEqual({ reset: false });
    expect(await auditFor(b.corr)).toEqual([]);
  });
});

describe("一覧 (grantsView) と自分のプラグイン (myPlugins)", () => {
  it("catalog の全プラグインを出し、D1 にだけ残る行は inCatalog:false で出す", async () => {
    await db
      .prepare("INSERT OR IGNORE INTO plugins (id, slug, published, updated_at) VALUES ('p-gone-plugin', 'gone-plugin', 1, 1)")
      .run();
    const v = await grantsView(db);
    expect(v.plugins.filter((p) => p.inCatalog).map((p) => p.slug)).toEqual(SLUGS);
    expect(v.plugins.find((p) => p.slug === "gone-plugin")).toMatchObject({ inCatalog: false, published: true });
    const u = await seedUser(testEnv());
    expect(v.users.find((x) => x.id === u.appUserId)).toBeUndefined(); // 後から足した人は前の一覧に無い
    const v2 = await grantsView(db);
    expect(v2.users.find((x) => x.id === u.appUserId)).toMatchObject({ signedIn: true, totp: false, role: "member" });
  });

  it("目録の skippedPlugins (MCP の経路から外したプラグイン) を、slug と理由のまま返す。その slug は目録の行に入れない", async () => {
    const v = await grantsView(db);
    expect(v.skippedPlugins).toEqual(catalog.skippedPlugins);
    const listed = new Set(v.plugins.filter((p) => p.inCatalog).map((p) => p.slug));
    for (const s of v.skippedPlugins) expect(listed.has(s.slug), s.slug).toBe(false);
  });

  it("付与されていて公開中のものだけを、MCP の追加のしかたと一緒に返す", async () => {
    const u = await seedUser(testEnv(), { signedUp: false });
    await setPublished(db, S1, true, actor());
    await setPublished(db, S2, false, actor());
    await seedAccess(db, {
      users: [],
      plugins: [{ slug: "gone-plugin", published: 1 }],
      grants: [
        { userId: u.appUserId, slug: S1 },
        { userId: u.appUserId, slug: S2 },
        { userId: u.appUserId, slug: "gone-plugin" },
      ],
    });
    const mine = await myPlugins(db, u.appUserId, "https://mcp.example.com");
    expect(mine.map((p) => p.slug)).toEqual([S1]);
    expect(mine[0]).toMatchObject({
      url: `https://mcp.example.com/${S1}/mcp`,
      claudeCommand: `claude mcp add --transport http ${S1} https://mcp.example.com/${S1}/mcp`,
      codexConfig: `[mcp_servers.${S1}]\nurl = "https://mcp.example.com/${S1}/mcp"`,
      codexLogin: `codex mcp login ${S1}`,
    });
  });
});

describe("監査ログ (listAudit / deleteAudit)", () => {
  async function insertAudit(at: number, userId: string, method: string): Promise<number> {
    const r = await db
      .prepare("INSERT INTO audit_log (at, event, user_id, plugin_id, method, allowed) VALUES (?1, 'mcp', ?2, ?3, ?4, 1) RETURNING id")
      .bind(at, userId, `p-${S1}`, method)
      .first<{ id: number }>();
    return r!.id;
  }

  it("新しい順に読み、nextBefore でページを送れる。利用者・プラグインで絞れる", async () => {
    const user = `u-audit-${crypto.randomUUID().slice(0, 8)}`;
    await seedAccess(db, { users: [{ id: user }], plugins: [{ slug: S1, published: 1 }], grants: [] });
    const ids: number[] = [];
    for (let i = 0; i < 5; i++) ids.push(await insertAudit(Date.now(), user, `tools/call#${i}`));
    const p1 = await listAudit(db, { limit: 2, userId: user });
    expect(p1.rows.map((r) => r.id)).toEqual([ids[4], ids[3]]);
    expect(p1.rows[0]).toMatchObject({ email: `${user}@example.test`, plugin: S1, allowed: true });
    const p2 = await listAudit(db, { limit: 2, userId: user, before: p1.nextBefore! });
    expect(p2.rows.map((r) => r.id)).toEqual([ids[2], ids[1]]);
    const p3 = await listAudit(db, { limit: 2, userId: user, before: p2.nextBefore! });
    expect(p3.rows.map((r) => r.id)).toEqual([ids[0]]);
    expect(p3.nextBefore).toBeNull();
    const byPlugin = await listAudit(db, { limit: 50, userId: user, plugin: S2 });
    expect(byPlugin.rows).toEqual([]);
  });

  it("日付の絞り込みは、印があれば id の範囲、無ければ at の範囲で行う", async () => {
    const user = `u-day-${crypto.randomUUID().slice(0, 8)}`;
    await seedAccess(db, { users: [{ id: user }], plugins: [{ slug: S1, published: 1 }], grants: [] });
    const d1 = Date.parse("2098-02-03T10:00:00Z");
    const a = await insertAudit(d1, user, "a");
    const b = await insertAudit(d1 + 86_400_000, user, "b"); // 翌日
    // 印が無いとき: at で絞る
    expect((await listAudit(db, { limit: 50, userId: user, day: "2098-02-03" })).rows.map((r) => r.id)).toEqual([a]);
    // 印があるとき: id の範囲 (翌日の印の手前まで)
    await db.prepare("INSERT OR REPLACE INTO day_marks (day, first_id) VALUES ('2098-02-03', ?1), ('2098-02-04', ?2)").bind(a, b).run();
    expect((await listAudit(db, { limit: 50, userId: user, day: "2098-02-03" })).rows.map((r) => r.id)).toEqual([a]);
    expect((await listAudit(db, { limit: 50, userId: user, day: "2098-02-04" })).rows.map((r) => r.id)).toContain(b);
    expect(await codeOf(listAudit(db, { limit: 1, day: "2001-13-99" }))).toBe("400:invalid_day");
  });

  it("消したことを 1 行残し、その行 (audit.delete) は API からは消せない", async () => {
    const user = `u-del-${crypto.randomUUID().slice(0, 8)}`;
    await seedAccess(db, { users: [{ id: user }], plugins: [{ slug: S1, published: 1 }], grants: [] });
    const x = await insertAudit(Date.now(), user, "x");
    const y = await insertAudit(Date.now(), user, "y");
    const a = actor();
    expect(await deleteAudit(db, [x, y, x, 999_999_999], a)).toEqual({ deleted: 2 });
    const mark = await db
      .prepare("SELECT id, method, reason FROM audit_log WHERE corr = ?1")
      .bind(a.corr)
      .first<{ id: number; method: string; reason: string }>();
    expect(mark).toMatchObject({ method: "audit.delete", reason: "deleted:2" });
    const before = await auditCount(db);
    expect(await deleteAudit(db, [mark!.id], actor())).toEqual({ deleted: 0 });
    expect(await auditCount(db)).toBe(before); // 何も消さなかったので、印も増えない
  });
});

describe("稼働状況 (listUsage)", () => {
  it("新しい日から読み、warnings の JSON を配列にする (壊れていれば空)", async () => {
    await db
      .prepare(
        `INSERT OR REPLACE INTO usage_daily (day, calls, denied, d1_rows_written, db_size_bytes, kv_writes_est, purge_backlog, warnings, computed_at)
         VALUES ('2099-01-02', 10, 1, 100, 2048, 5, 0, '["kv_writes: 72%"]', 1), ('2099-01-01', 3, 0, 9, 1024, 1, 0, 'not json', 1)`,
      )
      .run();
    const days = await listUsage(db, 2);
    expect(days.map((d) => [d.day, d.warnings])).toEqual([
      ["2099-01-02", ["kv_writes: 72%"]],
      ["2099-01-01", []],
    ]);
    expect(days[0]).toMatchObject({ calls: 10, denied: 1, d1RowsWritten: 100, dbSizeBytes: 2048, kvWritesEst: 5 });
  });
});
