// 画面 (web/api.ts) の応答の型の写しが、正本 (src/api/*.ts・src/oauth/connections.ts・src/auth/auth.ts) と同じこと。
// web/api.ts は、正本の file から import type できない (正本の file は D1Database などの Worker の型を使い、DOM の型で検査する
// tsconfig.web.json では通らない)。test は Worker の型で検査する tsconfig.json に入るので、両方を読んで型で照らす。
// 照らすのは tsc (expectTypeOf)。片方だけ欄を足す・型を変えると、typecheck が落ちる。
import { describe, expect, expectTypeOf, it } from "vitest";
import type { LoginMethod as ServerLoginMethod, Profile as ServerProfile, SessionRow as ServerSessionRow } from "../../src/api/account.ts";
import {
  MAX_AUDIT_DELETE as SERVER_MAX_AUDIT_DELETE,
  MAX_BULK as SERVER_MAX_BULK,
  type AuditRow as ServerAuditRow,
  type BulkResult as ServerBulkResult,
  type GrantsView as ServerGrantsView,
  type Pair as ServerPair,
  type PluginRow as ServerPluginRow,
  type UsageRow as ServerUsageRow,
  type UserRow as ServerUserRow,
  type listAudit,
} from "../../src/api/admin.ts";
import type { EmailChangeRequest as ServerEmailChangeRequest, PendingEmailChange as ServerPendingEmailChange } from "../../src/api/email-change.ts";
import type { MyPluginDetail as ServerMyPluginDetail, MyPlugin as ServerMyPlugin } from "../../src/api/my.ts";
import type { LocalRuntimeSpec as ServerLocalRuntimeSpec, PluginSpec as ServerPluginSpec } from "../../src/api/plugin-spec.ts";
import type { Viewer as ServerViewer } from "../../src/auth/auth.ts";
import type { ConnectionList as ServerConnectionList, Connection as ServerConnection } from "../../src/oauth/connections.ts";
import { MAX_AUDIT_DELETE, MAX_BULK } from "../../web/api.ts";
import type * as Web from "../../web/api.ts";

describe("web/api.ts の型の写しは、正本と同じ", () => {
  it("プラグインの仕様と、手元で動かす部品 (src/api/plugin-spec.ts)", () => {
    expectTypeOf<Web.LocalRuntimeSpec>().toEqualTypeOf<ServerLocalRuntimeSpec>();
    expectTypeOf<Web.PluginSpec>().toEqualTypeOf<ServerPluginSpec>();
  });

  it("管理の一覧・監査ログ・稼働状況 (src/api/admin.ts)", () => {
    expectTypeOf<Web.UserRow>().toEqualTypeOf<ServerUserRow>();
    expectTypeOf<Web.PluginRow>().toEqualTypeOf<ServerPluginRow>();
    expectTypeOf<Web.Pair>().toEqualTypeOf<ServerPair>();
    expectTypeOf<Web.GrantsView>().toEqualTypeOf<ServerGrantsView>();
    expectTypeOf<Web.AuditRow>().toEqualTypeOf<ServerAuditRow>();
    expectTypeOf<Web.AuditPage>().toEqualTypeOf<Awaited<ReturnType<typeof listAudit>>>();
    expectTypeOf<Web.UsageRow>().toEqualTypeOf<ServerUsageRow>();
    // 一括の応答は、bulkGrants の結果に、操作をまとめる corr を足したもの (src/api/app.ts の /grants/bulk)
    expectTypeOf<Web.BulkResult>().branded.toEqualTypeOf<ServerBulkResult & { corr: string }>();
  });

  it("自分のプラグイン (src/api/my.ts)", () => {
    expectTypeOf<Web.MyPlugin>().toEqualTypeOf<ServerMyPlugin>();
    expectTypeOf<Web.MyPluginDetail>().toEqualTypeOf<ServerMyPluginDetail>();
  });

  it("アカウントの設定 (src/api/account.ts・src/api/email-change.ts・src/oauth/connections.ts)", () => {
    expectTypeOf<Web.LoginMethod>().toEqualTypeOf<ServerLoginMethod>();
    expectTypeOf<Web.MyProfile>().toEqualTypeOf<ServerProfile>();
    expectTypeOf<Web.AccountSession>().toEqualTypeOf<ServerSessionRow>();
    expectTypeOf<Web.EmailChangeRequest>().toEqualTypeOf<ServerEmailChangeRequest>();
    expectTypeOf<Web.PendingEmailChange>().toEqualTypeOf<ServerPendingEmailChange>();
    expectTypeOf<Web.Connection>().toEqualTypeOf<ServerConnection>();
    expectTypeOf<Web.ConnectionList>().toEqualTypeOf<ServerConnectionList>();
  });

  it("viewer は、サーバーの Viewer (src/auth/auth.ts) のうち画面に返す欄と、password でログインできるか", () => {
    // /api/session は応答の型に名前を付けず、その場で組み立てる (src/api/app.ts)。画面に返さない id の欄は含めない
    expectTypeOf<Web.Viewer>().branded.toEqualTypeOf<Pick<ServerViewer, "email" | "role" | "mfa" | "twoFactorEnabled"> & { hasPassword: boolean }>();
  });

  it("一括の上限は、画面とサーバーで同じ値", () => {
    expect(MAX_BULK).toBe(SERVER_MAX_BULK);
    expect(MAX_AUDIT_DELETE).toBe(SERVER_MAX_AUDIT_DELETE);
  });
});
