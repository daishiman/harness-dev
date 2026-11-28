// 画面の pure な規則 (T08)。DOM も fetch も持たないので、workerd の vitest でそのまま試せる。
//
// 画面は「許可するか」を決めない (判定は Worker の API が持つ)。ここにあるのは
//   - URL と画面の対応
//   - 編集中の権限とサーバーの値の差分 (送る中身を組み立てるだけ)
//   - ボタンを出すかどうかの見た目の都合 (押しても API が最終の判定をする)
// に限る。

import { SLUG_RE } from "../src/api/slug.ts";
import { PASSWORD_MAX, PASSWORD_MIN } from "../src/auth/password-policy.ts";
import type { AuditRow, BulkResult, LoginMethod, Pair, Role, UserRow, Viewer } from "./api.ts";

// --- 画面の振り分け ------------------------------------------------------------------------

/**
 * guide は全員に共通の使い方、plugin-guide は付与されたプラグイン 1 つの入れ方と頼み方 (/my/<slug>)。
 * account は本人のアカウントの設定 (ログイン・確認コード・MCP の接続)。管理者も member も同じ画面を使う。
 */
export type Screen = "login" | "plugins" | "users" | "usage" | "audit" | "my" | "plugin-guide" | "guide" | "account";

const ADMIN_PATHS: Record<string, Screen> = {
  "/": "plugins",
  "/users": "users",
  "/usage": "usage",
  "/audit": "audit",
  "/my": "my",
  "/guide": "guide",
};

export interface NavItem {
  screen: Exclude<Screen, "login">;
  path: string;
  label: string;
}

/**
 * アカウントの設定。どちらの役割のナビにも最後に置く。
 * 画面の名前の正本はこの label で、ナビ・ヘッダーのメニューの項目・画面の題が同じ名前を使う。
 */
export const ACCOUNT_NAV: NavItem = { screen: "account", path: "/account", label: "アカウントの設定" };

export interface PageSection {
  /** 見出しの id。目次の link (`#<id>`) が指す。 */
  id: string;
  title: string;
}

/**
 * アカウントの設定の節を、上から出す順に並べる。見出しの id と名前の正本で、
 * Account.tsx は各節の見出しと、題の下の目次の両方をここから出す (目次と見出しの名前がずれない)。
 */
export const ACCOUNT_SECTIONS = {
  profile: { id: "account-profile", title: "あなたの情報" },
  email: { id: "account-email", title: "メールアドレスの変更" },
  password: { id: "account-password", title: "パスワード" },
  sessions: { id: "account-sessions", title: "ログインしている端末" },
  totp: { id: "account-totp", title: "確認コード" },
  connections: { id: "account-connections", title: "MCP の接続" },
} as const satisfies Record<string, PageSection>;

/**
 * 管理者のナビ。最上位の束は「プラグイン」。権限は「どのプラグインを、誰に」の順で付けるので、
 * プラグインの詳細 (/plugins/<slug>) の中に置く (前の「権限」の格子と「プラグイン」の一覧を 1 つにした)。
 */
export const ADMIN_NAV: readonly NavItem[] = [
  { screen: "plugins", path: "/", label: "プラグイン" },
  { screen: "users", path: "/users", label: "利用者" },
  { screen: "usage", path: "/usage", label: "稼働状況" },
  { screen: "audit", path: "/audit", label: "監査ログ" },
  { screen: "my", path: "/my", label: "自分のプラグイン" },
  { screen: "guide", path: "/guide", label: "使い方" },
  ACCOUNT_NAV,
];

export const MEMBER_NAV: readonly NavItem[] = [
  { screen: "my", path: "/my", label: "自分のプラグイン" },
  { screen: "guide", path: "/guide", label: "使い方" },
  ACCOUNT_NAV,
];

/** ナビで「いまここ」と示す項目。プラグイン 1 つの使い方は「自分のプラグイン」の下の画面なので、そちらを示す。 */
export function navScreenOf(screen: Screen): Screen {
  return screen === "plugin-guide" ? "my" : screen;
}

export function navFor(role: Role): readonly NavItem[] {
  return role === "admin" ? ADMIN_NAV : MEMBER_NAV;
}

/** 狭い画面の下のタブに並べる数の上限。この数のタブが狭い幅に並びきる理由 (左右の余白) は web/index.css の下のタブの注記にある。 */
export const BOTTOM_TAB_MAX = 5;

/**
 * 下のタブに直接並べる項目と、「その他」に畳む項目に分ける。上限に収まるなら全部を並べる。
 * 収まらないときは、上限より 1 つ少なく並べ、最後の 1 枠を「その他」に使う (項目は消さず、並びも変えない)。
 */
export function splitBottomTabs(items: readonly NavItem[], max = BOTTOM_TAB_MAX): { primary: readonly NavItem[]; more: readonly NavItem[] } {
  if (items.length <= max) return { primary: items, more: [] };
  return { primary: items.slice(0, max - 1), more: items.slice(max - 1) };
}

/** 横のナビを閉じたかを持つ localStorage の key。この端末の、この人だけの好み (サーバーには送らない)。 */
export const NAV_STORAGE_KEY = "plugin-mcp.nav";

export type NavState = "open" | "closed";

/** 持っていた値を読む。無い値・壊れた値は開いた形にする (初めての人がナビを見失わないように)。 */
export function parseNavState(raw: string | null | undefined): NavState {
  return raw === "closed" ? "closed" : "open";
}

/**
 * ヘッダーとログインの画面に出すサービス名。管理の権限を持たない人に「管理」の語を見せない。
 * role が null (ログインの前) は、まだ誰か分からないので member と同じ名前にする。
 */
export function serviceName(role: Role | null): string {
  return role === "admin" ? "Plugin MCP 管理" : "Plugin MCP";
}

export function homePath(role: Role): string {
  return role === "admin" ? "/" : "/my";
}

// slug の形は src/api/slug.ts の SLUG_RE (API と同じ)。形が違うものは、目録に問い合わせる前に捨てる。

/** `/<prefix>/<slug>` の slug。形が合わない・別の path なら null。 */
function slugAfter(prefix: "plugins" | "my", pathname: string): string | null {
  const m = new RegExp(`^/${prefix}/([^/]+)/?$`).exec(pathname);
  if (m === null || m[1] === undefined) return null;
  let slug: string;
  try {
    slug = decodeURIComponent(m[1]);
  } catch {
    return null;
  }
  return SLUG_RE.test(slug) ? slug : null;
}

/** `/plugins/<slug>` の slug (管理者のプラグインの詳細)。形が合わない・別の path なら null。 */
export function pluginSlugFromPath(pathname: string): string | null {
  return slugAfter("plugins", pathname);
}

/** `/my/<slug>` の slug (付与されたプラグイン 1 つの使い方)。形が合わない・別の path なら null。 */
export function mySlugFromPath(pathname: string): string | null {
  return slugAfter("my", pathname);
}

/** 付与されたプラグイン 1 つの使い方の URL。 */
export function myPluginPath(slug: string): string {
  return `/my/${encodeURIComponent(slug)}`;
}

/** プラグインを選んだ URL。null は一覧 (`/`)。 */
export function pluginPath(slug: string | null): string {
  return slug === null ? "/" : `/plugins/${encodeURIComponent(slug)}`;
}

export interface Resolved {
  screen: Screen;
  /** 今の URL を置き換える先 (history.replaceState)。置き換えない時は null */
  replace: string | null;
}

/**
 * URL を画面に直す。
 *   - TOTP まで済んでいない人は、どの URL でもログインの画面 (URL は変えない。済んだら元の画面に戻る)
 *   - 使い方 (/guide)・アカウントの設定 (/account)・付与されたプラグイン 1 つの使い方 (/my/<slug>) は、どちらの役割でも開ける
 *     (slug が付与されているかは画面が API で確かめる。付与されていなければ API は 404)
 *   - member はそれと /my だけ。他の URL は /my に置き換える
 *   - 管理者の `/plugins/<slug>` はプラグインの画面 (slug が目録に有るかは画面が API で確かめる)
 *   - 前の URL の `/plugins` と、形の合わない slug・知らない URL は / (プラグイン) に置き換える
 *   - 済んだ人が /login を開いたら、ホームへ置き換える (next があれば App が先に移る)
 */
export function resolveScreen(pathname: string, viewer: Viewer | null): Resolved {
  if (viewer === null || !viewer.mfa) return { screen: "login", replace: null };
  const home = homePath(viewer.role);
  if (pathname === "/login") return { screen: viewer.role === "admin" ? "plugins" : "my", replace: home };
  if (pathname === "/guide") return { screen: "guide", replace: null };
  if (pathname === "/account") return { screen: "account", replace: null };
  if (pathname.startsWith("/my/") && mySlugFromPath(pathname) !== null) return { screen: "plugin-guide", replace: null };
  if (viewer.role === "member") return { screen: "my", replace: pathname === "/my" ? null : "/my" };
  if (pathname.startsWith("/plugins/") && pluginSlugFromPath(pathname) !== null) return { screen: "plugins", replace: null };
  const screen = ADMIN_PATHS[pathname];
  if (screen === undefined) return { screen: "plugins", replace: "/" };
  return { screen, replace: null };
}

/**
 * ログインの後に戻る先。`/authorize` (MCP の接続の承認) で始まる同じ origin の path だけを通す。
 * `//evil` (別の host) や `\` を含むもの、URL として読めないものは捨てる (開いたままの転送を作らない)。
 */
export function safeNext(raw: string | null | undefined): string | null {
  if (typeof raw !== "string" || raw === "") return null;
  if (!raw.startsWith("/authorize")) return null;
  if (raw.startsWith("//") || raw.includes("\\")) return null;
  // 制御文字 (改行・tab など) を含むものは、ブラウザが削って別の path に読み替えうる
  for (let i = 0; i < raw.length; i += 1) {
    const c = raw.charCodeAt(i);
    if (c < 0x20 || c === 0x7f) return null;
  }
  try {
    const u = new URL(raw, "https://origin.invalid");
    if (u.origin !== "https://origin.invalid" || u.pathname !== "/authorize") return null;
    return `${u.pathname}${u.search}`;
  } catch {
    return null;
  }
}

/** 管理者は何もしなくても許可が無い状態にならない。停止・削除された人は session が残っていても viewer が無い。 */
export function isDenied(errorParam: string | null, hasAuthSession: boolean, viewer: Viewer | null): boolean {
  if (errorParam !== null && errorParam !== "") return true;
  return hasAuthSession && viewer === null;
}

// --- 権限の編集 (付ける・外すの差分) -------------------------------------------------------

/** 利用者と プラグインの組を、Set の鍵にする (id と slug にどんな文字が来ても衝突しない)。 */
export function gridKey(userId: string, slug: string): string {
  return JSON.stringify([userId, slug]);
}

export function parseKey(key: string): Pair {
  const [userId, slug] = JSON.parse(key) as [string, string];
  return { userId, slug };
}

export function grantSet(grants: readonly Pair[]): Set<string> {
  return new Set(grants.map((g) => gridKey(g.userId, g.slug)));
}

export interface GridDiff {
  grant: Pair[];
  revoke: Pair[];
}

/** サーバーの値 (original) と編集中の値 (desired) の差分。並びは鍵の順で決める (同じ入力なら同じ送信)。 */
export function diffGrid(original: ReadonlySet<string>, desired: ReadonlySet<string>): GridDiff {
  const grant = [...desired].filter((k) => !original.has(k)).sort().map(parseKey);
  const revoke = [...original].filter((k) => !desired.has(k)).sort().map(parseKey);
  return { grant, revoke };
}

export function diffSize(d: GridDiff): number {
  return d.grant.length + d.revoke.length;
}

/**
 * 読み直したサーバーの値に、まだ反映していない編集を載せ直す。
 *   - 反映が済んだ直後は、編集の差分がサーバー側に入っているので何も残らない
 *   - 「元に戻す」で読み直しても、その後に始めた編集は消さない
 *   - 消えた利用者・一覧から外れたプラグインの編集は捨てる (送っても API が拒む)
 */
export function rebaseGrid(
  oldOriginal: ReadonlySet<string>,
  desired: ReadonlySet<string>,
  newOriginal: ReadonlySet<string>,
  userIds: ReadonlySet<string>,
  slugs: ReadonlySet<string>,
): Set<string> {
  const pending = diffGrid(oldOriginal, desired);
  const alive = (p: Pair) => userIds.has(p.userId) && slugs.has(p.slug);
  const next = new Set(newOriginal);
  for (const p of pending.grant.filter(alive)) next.add(gridKey(p.userId, p.slug));
  for (const p of pending.revoke.filter(alive)) next.delete(gridKey(p.userId, p.slug));
  return next;
}

/** 反映の結果を取り消す送信。実際に変わった組だけを逆にする (元から付いていた組には触れない)。 */
export function invertBulk(result: Pick<BulkResult, "granted" | "revoked">): GridDiff {
  return { grant: [...result.revoked], revoke: [...result.granted] };
}

export function toggleKey(desired: ReadonlySet<string>, key: string): Set<string> {
  const next = new Set(desired);
  if (next.has(key)) next.delete(key);
  else next.add(key);
  return next;
}

const COLLATOR = new Intl.Collator("ja");

/**
 * 人の並び。所属 → 名前 → メールアドレスの順 (同じ部署の人がまとまり、付けてよいかを見比べやすい)。
 * 名前と所属が未登録の人は、それぞれ後ろに回す (直す操作を出すので、埋もれさせない順にはしない)。
 * 管理者も並べる (MCP を使うには管理者も権限が要る。check-and-audit は役割を見ない)。停止中の人も並べる。
 */
export function sortUsers(users: readonly UserRow[]): UserRow[] {
  const nullsLast = (a: string | null, b: string | null) =>
    a === b ? 0 : a === null ? 1 : b === null ? -1 : COLLATOR.compare(a, b);
  return [...users].sort((a, b) => nullsLast(a.org, b.org) || nullsLast(a.name, b.name) || COLLATOR.compare(a.email, b.email));
}

/** 人を一言で呼ぶ名前。名前が未登録ならメールアドレス。 */
export function personLabel(u: Pick<UserRow, "name" | "email">): string {
  return u.name ?? u.email;
}

/**
 * 監査ログの「誰が」。監査ログは内部の番号だけを持ち、名前とメールアドレスは利用者の表から引く。
 * 番号が無い記録 (ログイン前の拒否など) と、番号はあるが利用者が消えた記録を分けて言う。
 */
export function auditWho(r: Pick<AuditRow, "userId" | "email" | "name">): { main: string; sub: string | null } {
  if (r.userId === null) return { main: "利用者なし", sub: null };
  if (r.email === null) return { main: "削除された利用者", sub: null };
  return r.name === null ? { main: r.email, sub: null } : { main: r.name, sub: r.email };
}

/** 検索の語を揃える (全角英数を半角に、大文字を小文字に、前後の空白を除く)。 */
export function normalizeQuery(q: string): string {
  return q.normalize("NFKC").trim().toLowerCase();
}

/** どれかの欄に語が入っていれば true。空の語はすべてに当たる。 */
export function matchesQuery(fields: readonly (string | null)[], query: string): boolean {
  const q = normalizeQuery(query);
  if (q === "") return true;
  return fields.some((f) => f !== null && f.normalize("NFKC").toLowerCase().includes(q));
}

/**
 * 開いた時点で付いているものを先に、残りを後ろに分ける。並びは開いている間は変えない
 * (押した行が上へ飛ぶと、次に押そうとした行がずれる)。
 */
export function splitByInitial<T>(items: readonly T[], has: (t: T) => boolean): { initial: T[]; rest: T[] } {
  const initial: T[] = [];
  const rest: T[] = [];
  for (const t of items) (has(t) ? initial : rest).push(t);
  return { initial, rest };
}

/** 選んだ鍵をすべて付ける (on) か、すべて外す。 */
export function setKeys(desired: ReadonlySet<string>, keys: Iterable<string>, on: boolean): Set<string> {
  const next = new Set(desired);
  for (const k of keys) {
    if (on) next.add(k);
    else next.delete(k);
  }
  return next;
}

// --- 利用者・監査 --------------------------------------------------------------------------

export interface ActionAvailability {
  allowed: boolean;
  /** できない時に、行の中に出す理由 */
  reason: string | null;
}

/** 停止・再開・確認コードの再設定・削除を出すか。管理者の行は API でも 409 になるので、先に理由を出す。 */
export function userActions(row: UserRow): ActionAvailability {
  if (row.role === "admin") return { allowed: false, reason: "管理者は停止・削除できません" };
  return { allowed: true, reason: null };
}

/** 確認コードの再設定を出すか。まだ一度もログインしていない人は、消すものが無い。 */
export function totpResetAvailability(row: UserRow): ActionAvailability {
  if (row.role === "admin") return { allowed: false, reason: "管理者の確認コードはここでは再設定できません" };
  if (!row.totp) return { allowed: false, reason: "確認コードはまだ登録されていません" };
  return { allowed: true, reason: null };
}

/**
 * 名前・所属の入力の検査 (サーバーの normalizeText と同じ決まり)。送る前に同じ理由で止め、往復を減らす。
 * 制御文字 (タブ・改行など) は、空白に直さずに拒む (サーバーも直さずに 400 を返す)。
 */
export function profileTextError(raw: string, max: number, what: "名前" | "所属"): string | null {
  // eslint-disable-next-line no-control-regex
  if (/[\u0000-\u001f\u007f]/.test(raw)) return `${what}にタブや改行は使えません。消してから入力し直してください。`;
  const v = raw.replace(/[\s\u3000]+/gu, " ").trim();
  if (v.length === 0) return `${what}を入力してください。`;
  if ([...v].length > max) return `${what}は${max}文字までです。短くしてから入力し直してください。`;
  return null;
}

/** 監査ログの削除の記録そのものは消せない (消した事実を残す)。 */
export function auditSelectable(row: AuditRow): boolean {
  return !(row.event === "admin" && row.method === "audit.delete");
}

// --- 確認コード (TOTP) ---------------------------------------------------------------------

/** otpauth://totp/...?secret=XXXX の鍵を取り出す。読めない時は null。 */
export function totpSecretFromUri(uri: string): string | null {
  try {
    const u = new URL(uri);
    if (u.protocol !== "otpauth:") return null;
    const s = u.searchParams.get("secret");
    return s !== null && /^[A-Z2-7]+=*$/i.test(s) ? s.toUpperCase() : null;
  } catch {
    return null;
  }
}

/** 手で写しやすいよう 4 文字ごとに区切る (ABCD EFGH ...)。 */
export function groupSecret(secret: string): string {
  return secret.replace(/=+$/, "").replace(/(.{4})(?=.)/g, "$1 ");
}

/** 確認コードの入力を正規化する (全角数字・空白・ハイフンを許す)。6 桁にならなければ null。 */
export function normalizeOtp(raw: string): string | null {
  const half = raw.replace(/[０-９]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xfee0)).replace(/[\s\-ー－]/g, "");
  return /^\d{6}$/.test(half) ? half : null;
}

// --- 本人の情報とパスワード (アカウントの画面) ------------------------------------------------------

/** ログインの方法の呼び名。 */
export function loginLabel(m: LoginMethod): string {
  return m === "google" ? "Google" : "メールアドレスとパスワード";
}

/** 欄の近くに出す長さの決まり。値は src/auth/password-policy.ts が正本 (Better Auth も同じ値で検査する)。 */
export const PASSWORD_RULE = `${PASSWORD_MIN}〜${PASSWORD_MAX} 文字`;

export interface PasswordInput {
  current: string;
  next: string;
  /** 新しいパスワードを、打ち間違いを見つけるためにもう一度。 */
  confirm: string;
}

export type PasswordErrors = { [K in keyof PasswordInput]: string | null };

export const NO_PASSWORD_ERRORS: PasswordErrors = { current: null, next: null, confirm: null };

/** 欄ごとの誤りの文。画面の検査とサーバーの誤り (passwordFieldError) が同じ文を使う。 */
const PW_TEXT = {
  currentEmpty: "今のパスワードを入力してください。",
  currentWrong: "今のパスワードが違います。いまログインに使っているパスワードを入力し直してください。",
  nextEmpty: "新しいパスワードを入力してください。",
  tooShort: `新しいパスワードが短すぎます。${PASSWORD_MIN} 文字以上にしてください。`,
  tooLong: `新しいパスワードが長すぎます。${PASSWORD_MAX} 文字までにしてください。`,
  confirmEmpty: "確認のため、新しいパスワードをもう一度入力してください。",
  mismatch: "新しいパスワードと合いません。同じものをもう一度入力してください。",
} as const;

/**
 * 送る前の検査 (サーバーと同じ決まり)。長さは Better Auth と同じく length (UTF-16 の単位) で数える。
 * 空白も文字として数え、前後の空白を削らない (パスワードの一部として、そのまま送る)。
 */
export function passwordErrors(v: PasswordInput): PasswordErrors {
  const n = v.next.length;
  return {
    current: v.current === "" ? PW_TEXT.currentEmpty : null,
    next: n === 0 ? PW_TEXT.nextEmpty : n < PASSWORD_MIN ? PW_TEXT.tooShort : n > PASSWORD_MAX ? PW_TEXT.tooLong : null,
    confirm: v.confirm === "" ? PW_TEXT.confirmEmpty : v.confirm !== v.next ? PW_TEXT.mismatch : null,
  };
}

export function hasPasswordErrors(e: PasswordErrors): boolean {
  return e.current !== null || e.next !== null || e.confirm !== null;
}

/**
 * 入力し直して直った欄の誤りだけを消す (新しい誤りは、送ったときに出す)。
 * 確認の欄は新しいパスワードの欄と比べるので、新しいパスワードを直したときは確認の欄も見直す。
 */
export function clearFixedPassword(e: PasswordErrors, v: PasswordInput, edited: keyof PasswordInput): PasswordErrors {
  const now = passwordErrors(v);
  const keys: (keyof PasswordInput)[] = edited === "next" ? ["next", "confirm"] : [edited];
  const out = { ...e };
  for (const k of keys) if (out[k] !== null && now[k] === null) out[k] = null;
  return out;
}

/**
 * サーバーの誤り (src/api/account.ts の PASSWORD_FAILURES) を欄に振り分ける。
 * 欄の誤りでないもの (no_password・mfa_required など) は null を返し、画面はトーストで出す。
 */
export function passwordFieldError(code: string): Partial<PasswordErrors> | null {
  switch (code) {
    case "wrong_password":
      return { current: PW_TEXT.currentWrong };
    case "password_too_short":
      return { next: PW_TEXT.tooShort };
    case "password_too_long":
      return { next: PW_TEXT.tooLong };
    default:
      return null;
  }
}

// --- メールアドレスの変更の申請 ------------------------------------------------------------------

/** src/api/admin.ts の normalizeEmail と同じ決まり (前後の空白を削り、小文字にそろえてから形を見る)。 */
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const EMAIL_LEN_MAX = 254;

/** 欄の誤りの文。送る前の検査 (emailChangeError) とサーバーの誤り (emailChangeFieldError) が同じ文を使う。 */
const EMAIL_TEXT = {
  empty: "新しいメールアドレスを入力してください。",
  shape: "メールアドレスの形になっていません。「名前@ドメイン」の形で入力してください。",
  same: "今と同じメールアドレスです。新しいメールアドレスを入力してください。",
  exists: "このメールアドレスは、もう登録されているので申請できません。打ち間違いがなければ、管理者に伝えてください。",
  taken: "このメールアドレスは、ほかの人が変更を申請しています。打ち間違いがなければ、管理者に伝えてください。",
} as const;

/** サーバーが比べる形 (前後の空白を削った小文字)。画面に「この宛先で申請しました」と出すときにも使う。 */
export function normalizeNewEmail(raw: string): string {
  return raw.trim().toLowerCase();
}

/**
 * 送る前の検査。空・形・今と同じの順に見る (サーバーも形を先に見る)。
 * 登録済みか・ほかの人が申請中かは画面では分からないので、サーバーの誤り (emailChangeFieldError) で欄に出す。
 */
export function emailChangeError(raw: string, current: string): string | null {
  const v = normalizeNewEmail(raw);
  if (v === "") return EMAIL_TEXT.empty;
  if (v.length > EMAIL_LEN_MAX || !EMAIL_RE.test(v)) return EMAIL_TEXT.shape;
  if (v === normalizeNewEmail(current)) return EMAIL_TEXT.same;
  return null;
}

/** 申請の誤りのうち、入力を直せば通るものは欄の文にする。それ以外 (ログインの期限など) は null (toast で出す)。 */
export function emailChangeFieldError(code: string): string | null {
  switch (code) {
    case "invalid_email":
      return EMAIL_TEXT.shape;
    case "same_email":
      return EMAIL_TEXT.same;
    case "exists":
      return EMAIL_TEXT.exists;
    case "taken":
      return EMAIL_TEXT.taken;
    default:
      return null;
  }
}

// --- 一括の上限 ----------------------------------------------------------------------------

export function overLimit(count: number, max: number): boolean {
  return count > max;
}
