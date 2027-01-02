// 管理 UI から Worker の API を呼ぶ層 (T08)。
//
// 画面は判定を持たない。値はすべてここで API から取り、誤りは「何が起きたか + 次にすること」の
// 日本語に直して ApiFailure で返す。
//
// 型の正本は src の側にある。src/catalog.ts の型は、写さずに import type で読む (catalog.ts が import するのは pure な
// prep-text.ts だけなので、tsconfig.web.json の検査が通る)。src/api/*.ts・src/oauth/connections.ts の型は写す。
// import type でも、tsc は読んだ先の file を (その file の import の先まで) 検査する。src/api の file は D1Database などの
// Worker の型を使うので、DOM の型で検査する tsconfig.web.json では通らない。写しが正本と同じことは
// test/web/api-types.test.ts が型で照らす (test は Worker の型で検査するので、両方を読める)。
//
// 2 系統の応答がある:
//   - /api/* (Hono)        誤りは { error, detail? }
//   - /api/auth/* (Better Auth) 誤りは { code, message }
// どちらも csrf の都合で、GET 以外は同じ origin から application/json で送る。

import type { CatalogGuide, CatalogSkippedPlugin, ExcludedEntry, ExcludedKind, ExcludedVia } from "../src/catalog.ts";

export type { ExcludedEntry, ExcludedKind, ExcludedVia };

// --- 型 (src/api/admin.ts・my.ts・account.ts・app.ts の応答) ---------------------------------------

export type Role = "admin" | "member";
export type UserStatus = "active" | "suspended";

export interface Viewer {
  email: string;
  role: Role;
  /** この session で TOTP を通ったか */
  mfa: boolean;
  /** TOTP を登録済みか */
  twoFactorEnabled: boolean;
  /** password でログインできる人か (TOTP の登録で password の欄を出すか) */
  hasPassword: boolean;
}

export interface SessionInfo {
  viewer: Viewer | null;
  login: { google: boolean; password: boolean };
}

export interface UserRow {
  id: string;
  email: string;
  /** 名前と所属 (本人か管理者が入れる。権限を付けてよいかの判断に使う)。前からある行は null (未登録)。 */
  name: string | null;
  org: string | null;
  status: UserStatus;
  role: Role;
  createdAt: number;
  signedIn: boolean;
  totp: boolean;
}

export interface PluginRow {
  slug: string;
  name: string;
  description: string;
  version: string;
  skills: number;
  published: boolean;
  inCatalog: boolean;
  updatedAt: number | null;
}

export interface Pair {
  userId: string;
  slug: string;
}

export interface GrantsView {
  users: UserRow[];
  plugins: PluginRow[];
  grants: Pair[];
  /** MCP の経路から外したプラグイン (目録の skippedPlugins そのまま)。権限は付けられない。 */
  skippedPlugins: CatalogSkippedPlugin[];
}

export interface BulkResult {
  granted: Pair[];
  revoked: Pair[];
  corr: string;
}

export interface AuditRow {
  id: number;
  at: number;
  event: string;
  userId: string | null;
  email: string | null;
  name: string | null;
  plugin: string | null;
  method: string | null;
  allowed: boolean;
  reason: string | null;
  actor: string | null;
  corr: string | null;
}

export interface AuditPage {
  rows: AuditRow[];
  nextBefore: number | null;
}

export interface AuditFilter {
  before?: number | undefined;
  limit?: number | undefined;
  user?: string | undefined;
  plugin?: string | undefined;
  /** UTC の日付 (YYYY-MM-DD) */
  day?: string | undefined;
}

export interface UsageRow {
  day: string;
  calls: number;
  denied: number;
  d1RowsWritten: number;
  dbSizeBytes: number;
  kvWritesEst: number;
  purgeBacklog: number;
  warnings: string[];
  computedAt: number;
}

/** 手元で動かす部品の配り方 (src/api/plugin-spec.ts の LocalRuntimeSpec の写し。3 つの mode の意味は正本の注記にある)。 */
export type LocalRuntimeSpec =
  | { mode: "pack"; bytes: number; files: number; needs: string[]; hooks: { event: string; matcher: string }[] }
  | { mode: "off"; reason: string }
  | { mode: "none" };

/**
 * 利用者の画面に出す頼み方 (src/catalog.ts の CatalogGuide)。
 * source が "contract" なら作った人が書いた例、"derived" なら skill の説明から作った例。
 * skill があれば、その例は MCP の prompt (`/mcp__<slug>__<skill>`) に当たる。
 */
export type PluginGuide = CatalogGuide;

/** 1 つのプラグインの中身と、MCP として出すもの (src/api/plugin-spec.ts)。 */
export interface PluginSpec {
  slug: string;
  name: string;
  description: string;
  version: string;
  url: string;
  claudeCommand: string;
  skills: { id: string; name: string; description: string; userInvocable: boolean }[];
  tools: { name: string; title: string; description: string }[];
  scripts: { id: string; title: string }[];
  /** / で呼べるものの数 (skill と slash command の合計)。 */
  prompts: number;
  /** slash command (MCP の prompt として / の一覧に出る)。 */
  commands: { name: string; description: string; argumentHint: string }[];
  /** subagent (get_agent で定義を読み、手元の client (Claude Code・Codex) が subagent として動かす)。tools・model は MCP からは強制できない。 */
  agents: { name: string; description: string; tools: string; model: string }[];
  local: LocalRuntimeSpec;
  resources: number;
  /** MCP の本文に入れなかった部品。種類と届け方の組ごとの件数と、目録の理由 (同じ文は 1 つ)。 */
  excluded: { kind: ExcludedKind; via: ExcludedVia; files: number; reasons: string[] }[];
  guide: PluginGuide;
}

/** 名前と所属の上限 (src/api/admin.ts と同じ値。文字の数で数える)。 */
export const NAME_MAX = 60;
export const ORG_MAX = 80;

export interface MyPlugin {
  slug: string;
  name: string;
  description: string;
  url: string;
  claudeCommand: string;
  codexConfig: string;
  codexLogin: string;
}

/** 付与されたプラグイン 1 つの入れ方と使い方 (src/api/my.ts の MyPluginDetail)。 */
export interface MyPluginDetail extends MyPlugin {
  version: string;
  /** どのフォルダでも使える形で登録するコマンド (--scope user)。 */
  claudeUserCommand: string;
  guide: PluginGuide;
  /**
   * Claude Code の / の一覧に出るもの (MCP の prompt)。skill が先、プラグインの slash command が後。
   * argumentHint は command だけ (skill は "")。
   */
  commands: { kind: "skill" | "command"; prompt: string; name: string; description: string; argumentHint: string; slash: string }[];
  /** subagent (手元の client (Claude Code・Codex) が get_agent で定義を読み、subagent として動かす)。 */
  agents: { name: string; description: string }[];
  /** 手元で動かす部品 (script・hook・subagent と依存)。管理画面と同じ値。 */
  local: LocalRuntimeSpec;
  tools: { name: string; title: string; description: string }[];
  /**
   * この MCP では届かない部品 (MCP の本文に入れなかったもの)。1 件ずつ、どこの何で、なぜか。
   * via が none のものは手元へも届かない。それ以外は届け方 (/ の一覧・get_agent・prepare_runtime) で別に届く。
   */
  excluded: ExcludedEntry[];
}

/** ログインの方法 (src/api/account.ts の LoginMethod)。 */
export type LoginMethod = "google" | "password";

/**
 * 本人の情報 (src/api/account.ts の Profile)。名前・所属は本人も管理者も直せる。入っていなければ null。
 * logins は Google・password の順で、ログインに使える方法だけ。password のハッシュと token は出さない。
 */
export interface MyProfile {
  email: string;
  name: string | null;
  org: string | null;
  role: Role;
  logins: LoginMethod[];
}

/**
 * 本人の待っているメールアドレスの変更の申請 (src/api/email-change.ts の EmailChangeRequest)。
 * 管理者が承認するまで、今のアドレスのまま。1 人 1 件で、申請し直すと置き換わる。30 日で消える。
 */
export interface EmailChangeRequest {
  /** 新しいアドレス (小文字にそろえた値)。 */
  newEmail: string;
  /** 申請した日時 (ms)。 */
  createdAt: number;
}

/** 管理者の一覧の 1 行 (src/api/email-change.ts の PendingEmailChange)。古い順に並ぶ。 */
export interface PendingEmailChange extends EmailChangeRequest {
  userId: string;
  /** 今のアドレス (許可リストの鍵)。 */
  email: string;
  name: string | null;
  org: string | null;
  role: Role;
}

/** 申請を残しておく日数 (src/cron/daily.ts の EMAIL_CHANGE_KEEP_DAYS と同じ値)。 */
export const EMAIL_CHANGE_KEEP_DAYS = 30;

/** 本人のログイン 1 つ (src/api/account.ts の SessionRow)。IP アドレス・ブラウザの名前は出さない (docs/personal-data.md 2)。 */
export interface AccountSession {
  id: string;
  createdAt: number;
  expiresAt: number;
  /** いま画面を開いている、このログインか (ここでは終わらせられない。ログアウトを使う)。 */
  current: boolean;
}

/** MCP の接続 1 つ (src/oauth/connections.ts の Connection。docs/personal-data.md 2a)。 */
export interface Connection {
  /** 切るときに使う id (画面には出さない)。 */
  id: string;
  plugin: string | null;
  /** つないだアプリが名乗った名前。名乗っていなければ null。 */
  client: string | null;
  createdAt: number;
  /** つながずにいると切れる日時。期限の無いものは null。 */
  expiresAt: number | null;
}

export interface ConnectionList {
  connections: Connection[];
  /** 多すぎて、残りを出していない。 */
  truncated: boolean;
}

/** 一括の上限 (src/api/admin.ts と同じ値。超える前に画面で止める)。 */
export const MAX_BULK = 2000;
export const MAX_AUDIT_DELETE = 500;

// --- 誤り ----------------------------------------------------------------------------------

/** 画面に出す誤り。message は「何が起きたか」、next は「次にすること」。 */
export class ApiFailure extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly next: string,
    readonly detail?: unknown,
  ) {
    super(message);
    this.name = "ApiFailure";
  }
}

interface Explained {
  message: string;
  next: string;
}

/** API の code を日本語の 2 文に直す。知らない code は一般の文にする (code を画面に出さない)。 */
export function explain(status: number, code: string, detail?: unknown): Explained {
  switch (code) {
    case "unauthenticated":
      return { message: "ログインの有効期限が切れました。", next: "もう一度ログインしてください。" };
    case "mfa_required":
      return { message: "確認コードの入力がまだ済んでいません。", next: "ログインの画面で確認コードを入力してください。" };
    case "forbidden":
      return { message: "この操作は管理者だけができます。", next: "管理者に依頼してください。" };
    case "csrf":
      return { message: "画面の外から送られた要求として止めました。", next: "画面を読み込み直してから、もう一度操作してください。" };
    case "too_large":
      return { message: "一度に送る量が多すぎます。", next: "対象を分けて、少しずつ操作してください。" };
    case "too_many": {
      const max = typeof detail === "object" && detail !== null && "max" in detail ? Number((detail as { max: unknown }).max) : NaN;
      const limit = Number.isFinite(max) ? `${max.toLocaleString("ja-JP")}件まで` : "上限まで";
      return { message: `一度に操作できるのは${limit}です。`, next: "対象を減らして、もう一度操作してください。" };
    }
    case "unknown_plugin":
      return { message: "一覧に無いプラグインが含まれていました。", next: "画面を読み込み直してから、もう一度操作してください。" };
    case "unknown_user":
      return { message: "既に削除された利用者が含まれていました。", next: "画面を読み込み直してから、もう一度操作してください。" };
    case "conflict":
      return { message: "同じ組に付与と取消の両方が含まれていました。", next: "どちらか一方にしてから、もう一度操作してください。" };
    case "invalid_email":
      return { message: "メールアドレスの形になっていません。", next: "「名前@ドメイン」の形で入力してください。" };
    case "invalid_name":
      return { message: `名前は 1〜${NAME_MAX} 文字で、改行などを含めずに入力してください。`, next: "名前を入力し直してください。" };
    case "invalid_org":
      return { message: `所属は 1〜${ORG_MAX} 文字で、改行などを含めずに入力してください。`, next: "所属を入力し直してください。" };
    case "exists":
      return { message: "このメールアドレスは既に登録されています。", next: "一覧から既存の利用者を探してください。" };
    // メールアドレスの変更の申請 (src/api/email-change.ts)。承認・却下の exists・not_found は EMAIL_REVIEW の言い方にする
    case "same_email":
      return { message: "今と同じメールアドレスです。", next: "新しいメールアドレスを入力してください。" };
    case "taken":
      return {
        message: "このメールアドレスは、ほかの人が変更を申請しています。",
        next: "打ち間違いがなければ、管理者に伝えてください。",
      };
    case "request_changed":
      return {
        message: "確かめている間に、申請が取り下げられたか、書き直されました。",
        next: "一覧を読み込み直して、今の申請を確かめてください。",
      };
    case "admin_target":
      return { message: "管理者には、この操作をできません。", next: "対象を利用者 (member) に変えてください。" };
    case "not_found":
      return { message: "対象が見つかりませんでした。", next: "画面を読み込み直して、最新の一覧を確かめてください。" };
    case "current_session":
      return { message: "いま使っているログインは、ここでは終わらせられません。", next: "終わらせるときは、右上のメニューからログアウトしてください。" };
    case "invalid_day":
      return { message: "日付の形が正しくありません。", next: "日付の欄から選び直してください。" };
    case "invalid_json":
    case "invalid_input":
    case "invalid_query":
      return { message: "送った内容の形が正しくありません。", next: "画面を読み込み直してから、もう一度操作してください。" };
    // 開発のときの見本のデータ (web/dev-fixture.ts) は読むだけ
    case "fixture_read_only":
      return { message: "見本のデータでは変更できません。", next: "変更を試すときは、見本を終えてログインしてください。" };
    // Better Auth (code は大文字)
    case "INVALID_EMAIL_OR_PASSWORD":
      return { message: "メールアドレスかパスワードが違います。", next: "入力を確かめて、もう一度ログインしてください。" };
    case "INVALID_CODE":
      return { message: "確認コードが違います。", next: "認証アプリに今出ている 6 桁を入力してください。" };
    case "TOO_MANY_ATTEMPTS_REQUEST_NEW_CODE":
    case "ACCOUNT_TEMPORARILY_LOCKED":
      return { message: "確認コードの試行が多すぎるため、一時的に止めています。", next: "5 分ほど待ってから、もう一度入力してください。" };
    case "INVALID_TWO_FACTOR_COOKIE":
      return { message: "確認コードの入力の期限が切れました。", next: "もう一度ログインからやり直してください。" };
    case "FAILED_TO_CREATE_SESSION":
      // 許可リストに無い・停止中の人は databaseHooks が session を作らせない
      return { message: "このアカウントには利用の許可がありません。", next: "管理者に、利用者として追加されているか確かめてもらってください。" };
    case "TOTP_ALREADY_ENABLED":
      return { message: "確認コードは既に登録されています。", next: "認証アプリに出ている 6 桁を入力してください。" };
    case "INVALID_PASSWORD":
      return { message: "パスワードが違います。", next: "ログインに使っているパスワードを入力し直してください。" };
    case "no_password":
      return {
        message: "このアカウントはパスワードを使っていません。",
        next: "Google でログインしている人は、Google のアカウントの画面でパスワードを変えてください。",
      };
    default:
      if (status === 429) return { message: "短い時間に操作が多すぎます。", next: "少し待ってから、もう一度操作してください。" };
      if (status >= 500 || status === 0)
        return { message: "サーバーで問題が起きたため、操作を完了できませんでした。", next: "少し待ってから、もう一度操作してください。" };
      return { message: "操作を完了できませんでした。", next: "画面を読み込み直してから、もう一度操作してください。" };
  }
}

function failure(status: number, code: string, detail?: unknown): ApiFailure {
  const e = explain(status, code, detail);
  return new ApiFailure(status, code, e.message, e.next, detail);
}

// --- 呼び出し ------------------------------------------------------------------------------

type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

/** 要求を送る口。既定は fetch そのもの。 */
export type Transport = (path: string, init: RequestInit) => Promise<Response>;
let transport: Transport = (path, init) => fetch(path, init);

/**
 * 送る口を差し替える。開発のときだけ、見本のデータで画面を描くために使う (web/dev-fixture.ts。本番の build には入らない)。
 * ここに import.meta.env を書かないのは、画面の規則の試験 (test/web) が vite の型を持たずに api.ts を読むため。
 */
export function setTransport(t: Transport): void {
  transport = t;
}

async function send(method: Method, path: string, body?: unknown): Promise<Response> {
  // credentials は書かない。fetch の既定の same-origin (同じ origin へだけ session の cookie を送る) をそのまま使う。
  // 書くと、画面の規則の試験 (test/web) が Worker の型で api.ts を読んだときに、Worker の RequestInit に無い項目として落ちる
  const init: RequestInit = { method, headers: { Accept: "application/json" } };
  if (method !== "GET") {
    init.headers = { Accept: "application/json", "Content-Type": "application/json" };
    init.body = JSON.stringify(body ?? {});
  }
  try {
    return await transport(path, init);
  } catch {
    // 通信そのものが失敗した (オフライン・Worker が落ちている)
    throw new ApiFailure(0, "network", "サーバーにつながりませんでした。", "通信の状態を確かめてから、もう一度操作してください。");
  }
}

async function readJson(res: Response): Promise<unknown> {
  const text = await res.text();
  if (text === "") return null;
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return null;
  }
}

/** /api/* (Hono) を呼ぶ。2xx 以外は { error, detail } を ApiFailure にする。 */
async function call<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const res = await send(method, path, body);
  const data = await readJson(res);
  if (!res.ok) {
    const o = (data ?? {}) as { error?: unknown; detail?: unknown };
    throw failure(res.status, typeof o.error === "string" ? o.error : "", o.detail);
  }
  return data as T;
}

/**
 * 同じ code でも、操作によって言い方を変える文 (code → 文)。
 * exists は「利用者の追加」では既にいる人のこと、「メールアドレスの変更」では新しいアドレスが使われていること。
 */
type Wording = Readonly<Partial<Record<string, Explained>>>;

/** 管理者が申請を承認・却下するとき。 */
const EMAIL_REVIEW: Wording = {
  exists: {
    message: "新しいメールアドレスは、もうほかの登録で使われています。",
    next: "承認はできません。却下して、本人に別のアドレスで申請し直すよう伝えてください。",
  },
  not_found: {
    message: "この申請は、もうありません。",
    next: "本人が取り下げたか、ほかの管理者が済ませました。一覧を読み込み直してください。",
  },
};

/** call と同じ。ただし wording にある code は、その操作の言い方に直す。 */
async function callWith<T>(wording: Wording, method: Method, path: string, body?: unknown): Promise<T> {
  try {
    return await call<T>(method, path, body);
  } catch (e) {
    const w = e instanceof ApiFailure ? wording[e.code] : undefined;
    if (!(e instanceof ApiFailure) || w === undefined) throw e;
    throw new ApiFailure(e.status, e.code, w.message, w.next, e.detail);
  }
}

/** /api/auth/* (Better Auth) を呼ぶ。2xx 以外は { code, message } を ApiFailure にする。 */
async function callAuth<T>(path: string, body?: unknown): Promise<T> {
  const res = await send("POST", `/api/auth${path}`, body);
  const data = await readJson(res);
  if (!res.ok) {
    const o = (data ?? {}) as { code?: unknown };
    throw failure(res.status, typeof o.code === "string" ? o.code : "");
  }
  return data as T;
}

function qs(params: Record<string, string | number | undefined>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "") sp.set(k, String(v));
  const s = sp.toString();
  return s === "" ? "" : `?${s}`;
}

const enc = encodeURIComponent;

export const api = {
  session: () => call<SessionInfo>("GET", "/api/session"),
  myPlugins: () => call<{ plugins: MyPlugin[] }>("GET", "/api/my/plugins"),
  myPlugin: (slug: string) => call<MyPluginDetail>("GET", `/api/my/plugins/${enc(slug)}`),

  grants: () => call<GrantsView>("GET", "/api/grants"),
  bulk: (grant: Pair[], revoke: Pair[]) => call<BulkResult>("POST", "/api/grants/bulk", { grant, revoke }),

  addUser: (email: string, name: string, org: string) =>
    call<{ user: { id: string; email: string; name: string; org: string } }>("POST", "/api/users", { email, name, org }),
  setProfile: (id: string, name: string, org: string) =>
    call<{ changed: boolean; name: string; org: string }>("PUT", `/api/users/${enc(id)}/profile`, { name, org }),
  /** 待っているメールアドレスの変更の申請 (古い順)。 */
  emailChanges: () => call<{ requests: PendingEmailChange[] }>("GET", "/api/users/email-changes"),
  /** 承認すると、その人の Google の結び付きが外れる (次は新しいアドレスの Google でログインする)。email は新しいアドレス。 */
  approveEmailChange: (id: string) =>
    callWith<{ approved: true; email: string }>(EMAIL_REVIEW, "POST", `/api/users/${enc(id)}/email-change/approve`),
  rejectEmailChange: (id: string) =>
    callWith<{ rejected: true }>(EMAIL_REVIEW, "POST", `/api/users/${enc(id)}/email-change/reject`),
  deleteUser: (id: string) => call<{ deleted: true }>("DELETE", `/api/users/${enc(id)}`),
  setStatus: (id: string, status: UserStatus) => call<{ changed: boolean }>("PATCH", `/api/users/${enc(id)}`, { status }),
  resetTotp: (id: string) => call<{ reset: boolean }>("POST", `/api/users/${enc(id)}/reset-totp`),

  pluginSpec: (slug: string) => call<PluginSpec>("GET", `/api/plugins/${enc(slug)}`),
  setPublished: (slug: string, published: boolean) =>
    call<{ changed: boolean }>("PUT", `/api/plugins/${enc(slug)}`, { published }),

  usage: (days = 30) => call<{ days: UsageRow[] }>("GET", `/api/usage${qs({ days })}`),
  audit: (f: AuditFilter = {}) =>
    call<AuditPage>("GET", `/api/audit${qs({ before: f.before, limit: f.limit, user: f.user, plugin: f.plugin, day: f.day })}`),
  deleteAudit: (ids: number[]) => call<{ deleted: number }>("DELETE", "/api/audit", { ids }),

  // アカウントの画面 (本人)。一覧は画面を開いたときだけ読む (MCP の接続の一覧は KV の list を 1 回使う)。
  myProfile: () => call<MyProfile>("GET", "/api/me/profile"),
  /** 名前と所属を直す (検査は管理者が直すときと同じ)。同じ値なら changed:false。 */
  setMyProfile: (name: string, org: string) =>
    call<{ changed: boolean; name: string; org: string }>("PATCH", "/api/me/profile", { name, org }),
  myEmailChange: () => call<{ request: EmailChangeRequest | null }>("GET", "/api/me/email-change"),
  /**
   * 申請する (前の申請は置き換わる)。同じアドレスでもう一度申請すると changed:false。
   * 入力の誤り (invalid_email・same_email・exists・taken) は、画面が logic.ts の emailChangeFieldError で欄に出す。
   */
  requestEmailChange: (newEmail: string) =>
    call<{ changed: boolean; request: EmailChangeRequest }>("POST", "/api/me/email-change", { newEmail }),
  /** 取り下げる。もう無ければ (承認・却下の後) cancelled:false。 */
  cancelEmailChange: () => call<{ cancelled: boolean }>("DELETE", "/api/me/email-change"),
  /** この端末はログインしたまま、ほかの端末のログインを終わらせる (ended はその件数)。MCP の接続は切らない。 */
  changeMyPassword: (currentPassword: string, newPassword: string) =>
    call<{ changed: true; ended: number }>("POST", "/api/me/password", { currentPassword, newPassword }),
  mySessions: () => call<{ sessions: AccountSession[] }>("GET", "/api/me/sessions"),
  revokeMySession: (id: string) => call<{ revoked: true }>("DELETE", `/api/me/sessions/${enc(id)}`),
  myConnections: () => call<ConnectionList>("GET", "/api/me/connections"),
  revokeMyConnection: (id: string) => call<{ revoked: true }>("DELETE", `/api/me/connections/${enc(id)}`),

  // 利用者の画面 (管理者が member に)。
  endUserSessions: (id: string) => call<{ ended: number }>("DELETE", `/api/users/${enc(id)}/sessions`),
  userConnections: (id: string) => call<ConnectionList>("GET", `/api/users/${enc(id)}/connections`),
  revokeUserConnection: (id: string, grantId: string) =>
    call<{ revoked: true }>("DELETE", `/api/users/${enc(id)}/connections/${enc(grantId)}`),
};

export const auth = {
  /** TOTP を登録済みの人は { twoFactorRedirect: true } が返り、まだ session はできない。 */
  signInEmail: (email: string, password: string) =>
    callAuth<{ twoFactorRedirect?: boolean }>("/sign-in/email", { email, password }),
  /**
   * Google の画面へ移る URL が返る (session はできるが、mfa は TOTP の確認まで付かない)。
   * 許可リストに無い人は databaseHooks が session を作らせないので、Better Auth は errorCallbackURL へ戻す。
   */
  signInGoogle: (callbackURL: string, errorCallbackURL: string) =>
    callAuth<{ url?: string; redirect?: boolean }>("/sign-in/social", { provider: "google", callbackURL, errorCallbackURL }),
  /** Better Auth の session があるか (許可リストの判定より手前)。無ければ null。 */
  getSession: async (): Promise<{ session: unknown } | null> => {
    const res = await send("GET", "/api/auth/get-session");
    if (!res.ok) return null;
    const data = await readJson(res);
    return data !== null && typeof data === "object" && "session" in data ? (data as { session: unknown }) : null;
  },
  /** TOTP の鍵を作る。返るのは otpauth の URI だけ (backup code は出さない)。 */
  enableTotp: (password?: string) =>
    callAuth<{ totpURI: string }>("/two-factor/enable", password === undefined ? {} : { password }),
  /**
   * 登録済みの確認コードを消す (登録し直す最初の段)。password でログインできる人は password が要る。
   * session は作り直される (mfa の印は引き継ぐ) ので、続けて enableTotp と verifyTotp で新しい鍵を入れる。
   */
  disableTotp: (password?: string) =>
    callAuth<{ status: boolean }>("/two-factor/disable", password === undefined ? {} : { password }),
  /** 確認コードを確かめる。通ると session に mfa の印が付く。 */
  verifyTotp: (code: string) => callAuth<unknown>("/two-factor/verify-totp", { code }),
  signOut: () => callAuth<unknown>("/sign-out"),
};
