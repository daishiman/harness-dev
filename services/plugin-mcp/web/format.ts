// 表示用の文言に直す pure な関数 (T08)。
//
// 画面に ISO の日時・コード値 (event・method・reason・warning の key) をそのまま出さない。
// ここで日本語の名前に直し、知らない値は「その他」にまとめる (中身の文字列は監査の詳細でだけ見せる)。

import { EXCLUDED_KINDS, EXCLUDED_VIAS, ROUTE_TEXT } from "../src/catalog.ts";
import { ROUTE_ROW } from "../src/route-table.ts";
import type { ExcludedKind, ExcludedVia } from "./api.ts";

// --- 日時 ----------------------------------------------------------------------------------

const DATE_TIME = new Intl.DateTimeFormat("ja-JP", {
  year: "numeric",
  month: "long",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

const DAY_ONLY = new Intl.DateTimeFormat("ja-JP", { year: "numeric", month: "long", day: "numeric" });
const DAY_ONLY_UTC = new Intl.DateTimeFormat("ja-JP", { year: "numeric", month: "long", day: "numeric", timeZone: "UTC" });

/** epoch ms を「2026年11月26日 10:05」(閲覧者の地域の時刻) にする。 */
export function formatDateTime(ms: number | null | undefined): string {
  if (ms === null || ms === undefined || !Number.isFinite(ms)) return "記録なし";
  return DATE_TIME.format(new Date(ms));
}

/** epoch ms を「2026年11月26日」(閲覧者の地域の日付) にする。日だけ分かればよい列 (追加日など) に使う。 */
export function formatDate(ms: number | null | undefined): string {
  if (ms === null || ms === undefined || !Number.isFinite(ms)) return "記録なし";
  return DAY_ONLY.format(new Date(ms));
}

/** UTC の日付 (YYYY-MM-DD) を「2026年11月25日」にする。稼働状況と監査の日付は UTC で数えている。 */
export function formatUtcDay(day: string): string {
  const t = Date.parse(`${day}T00:00:00Z`);
  if (Number.isNaN(t)) return day;
  return DAY_ONLY_UTC.format(new Date(t));
}

// --- 数 ------------------------------------------------------------------------------------

const INT = new Intl.NumberFormat("ja-JP", { maximumFractionDigits: 0 });
const ONE_DECIMAL = new Intl.NumberFormat("ja-JP", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

export function formatInt(n: number): string {
  return INT.format(n);
}

/** bytes を MB (1 MB = 1,048,576 bytes) にし、小数 1 桁で返す。単位は列ヘッダーに置く。 */
export function bytesToMb(bytes: number): string {
  return ONE_DECIMAL.format(bytes / (1024 * 1024));
}

/** 0〜1 を超えうる割合を、整数の % にする (切り捨てない。70.4% は 70)。 */
export function percentOf(value: number, limit: number): number {
  if (!(limit > 0)) return 0;
  return Math.round((value / limit) * 100);
}

// --- 無料枠の警告 --------------------------------------------------------------------------

export type WarningKey =
  | "worker_requests"
  | "d1_rows_written"
  | "d1_rows_read"
  | "kv_writes"
  | "kv_lists"
  | "kv_deletes"
  | "d1_size_bytes"
  | "register_attempts"
  | "purge_backlog";

const WARNING_LABELS: Record<WarningKey, string> = {
  worker_requests: "Worker の呼び出し",
  d1_rows_written: "D1 の書込み行",
  d1_rows_read: "D1 の読み取り行",
  kv_writes: "KV の書込み",
  kv_lists: "KV の一覧の読み出し",
  kv_deletes: "KV の削除",
  d1_size_bytes: "D1 の容量",
  register_attempts: "client の登録の試行",
  purge_backlog: "期限切れの監査ログの消し残り",
};

export interface ParsedWarning {
  key: WarningKey | "unknown";
  label: string;
  /** 上限のある項目の値と上限 (消し残りは value だけ) */
  value: number | null;
  limit: number | null;
  /** 上限に対する割合 (%)。上限の無い項目は null */
  percent: number | null;
  /** 画面に出す 1 文 */
  text: string;
}

function isWarningKey(k: string): k is WarningKey {
  return Object.hasOwn(WARNING_LABELS, k);
}

/** `<key>:<値>/<上限>` (消し残りは `purge_backlog:<件数>`) を読む。形の違う文字列も落とさず「その他」にする。 */
export function parseWarning(raw: string): ParsedWarning {
  const m = /^([a-z0-9_]+):(\d+)(?:\/(\d+))?$/.exec(raw);
  if (!m || !isWarningKey(m[1] ?? "")) {
    return { key: "unknown", label: "その他の警告", value: null, limit: null, percent: null, text: "その他の警告があります" };
  }
  const key = m[1] as WarningKey;
  const label = WARNING_LABELS[key];
  const value = Number(m[2]);
  const limit = m[3] === undefined ? null : Number(m[3]);
  if (key === "purge_backlog" || limit === null) {
    return { key, label, value, limit: null, percent: null, text: `${label}が${formatInt(value)}件あります` };
  }
  const percent = percentOf(value, limit);
  const shown =
    key === "d1_size_bytes" ? `${bytesToMb(value)} MB / ${bytesToMb(limit)} MB` : `${formatInt(value)} / ${formatInt(limit)}`;
  return { key, label, value, limit, percent, text: `${label}が上限の${percent}%に達しました (${shown})` };
}

// --- 監査ログ ------------------------------------------------------------------------------

const EVENT_LABELS: Record<string, string> = {
  mcp: "MCP の呼び出し",
  authorize: "接続の承認",
  token: "token の発行",
  register: "client の登録",
  admin: "管理の操作",
  account: "本人のアカウントの操作",
  runtime: "手元の部品の取得",
};

export function eventLabel(event: string): string {
  return EVENT_LABELS[event] ?? "その他";
}

const ADMIN_METHOD_LABELS: Record<string, string> = {
  grant: "権限を付与",
  revoke: "権限を取消",
  "user.add": "利用者を追加",
  "user.profile": "名前と所属を変更",
  "user.delete": "利用者を削除",
  "user.suspend": "利用者を停止",
  "user.resume": "利用者を再開",
  "totp.reset": "確認コードを再設定",
  publish: "プラグインを公開",
  unpublish: "プラグインを非公開",
  "audit.delete": "監査ログを削除",
  "session.revoke": "ログインを終了",
  "connection.list": "MCP の接続を表示",
  "connection.revoke": "MCP の接続を切断",
};

/** 本人がアカウントの画面でした操作 (src/api/account.ts)。管理者が member にした同じ操作は ADMIN_METHOD_LABELS。 */
const ACCOUNT_METHOD_LABELS: Record<string, string> = {
  "session.revoke": "ほかの端末のログインを終了",
  "connection.list": "自分の MCP の接続を表示",
  "connection.revoke": "自分の MCP の接続を切断",
};

const MCP_METHOD_LABELS: Record<string, string> = {
  initialize: "接続の開始",
  "notifications/initialized": "接続の確定",
  ping: "疎通の確認",
  "tools/list": "ツールの一覧",
  "prompts/list": "プロンプトの一覧",
  "prompts/get": "プロンプトの取得",
  "resources/list": "資料の一覧",
  "resources/templates/list": "資料の雛形の一覧",
  "resources/read": "資料の読み取り",
};

/** 監査の method を日本語にする。MCP の tools/call は tool 名まで残す (例: tools/call:run-x)。 */
export function methodLabel(event: string, method: string | null): string {
  if (method === null) return "—";
  if (event === "admin") return ADMIN_METHOD_LABELS[method] ?? "その他の管理の操作";
  if (event === "account") return ACCOUNT_METHOD_LABELS[method] ?? "その他のアカウントの操作";
  if (event === "authorize") return method === "approve" ? "承認" : method === "view" ? "承認の画面を表示" : "その他";
  if (event === "token") {
    if (method === "authorization_code") return "初回の発行";
    if (method === "refresh_token") return "更新";
    return "その他";
  }
  if (event === "register") return "登録";
  // prepare_runtime が出した URL から、runtime pack (script・hook・subagent を含むプラグインの木) を落とした (src/runtime/route.ts)。
  if (event === "runtime") return method === "runtime_download" ? "部品の pack を取得" : "その他";
  if (event === "mcp") {
    if (method.startsWith("tools/call")) {
      const tool = method.slice("tools/call".length).replace(/^[:/ ]/, "");
      if (tool === "") return "ツールの実行";
      return tool === "?" ? "ツールの実行 (名前の形が不正)" : `ツールの実行 (${tool})`;
    }
    return MCP_METHOD_LABELS[method] ?? "その他の呼び出し";
  }
  return "その他";
}

const REASON_LABELS: Record<string, string> = {
  no_user: "許可リストに無い",
  suspended: "停止中",
  no_plugin: "プラグインが無い",
  unpublished: "非公開",
  no_grant: "権限が無い",
  rate_limited: "回数の上限",
  error: "サーバーの問題",
  rejected: "登録の内容が不正",
};

/** 拒否の理由を日本語にする。audit.delete の 'deleted:N' は件数の文にする。 */
export function reasonLabel(reason: string | null): string {
  if (reason === null) return "—";
  const del = /^deleted:(\d+)$/.exec(reason);
  if (del) return `${formatInt(Number(del[1]))}件を削除`;
  return REASON_LABELS[reason] ?? "その他";
}

/** 利用者の状態を、記号と文言の組で返す (色だけに頼らない)。 */
export function userStatusLabel(status: "active" | "suspended"): { text: string; tone: "success" | "warning" } {
  return status === "active" ? { text: "✓ 有効", tone: "success" } : { text: "! 停止中", tone: "warning" };
}

// --- MCP の本文に入れない部品 --------------------------------------------------------------

/**
 * 部品の種類の名前 (利用者の画面の「この MCP で届かないもの」の各行と、管理者の画面の件数の行)。
 * 正本は src/route-table.ts の ROUTE_ROW の userLabel (import の無い pure な module なので、画面の bundle に入れてよい)。
 * 管理者の画面も userLabel を使う。adminLabel は置き場所を括弧で添えた名前で、後ろに「のファイル 4件」を付けると読みにくい。
 */
export function excludedKindLabel(kind: ExcludedKind): string {
  return ROUTE_ROW[kind].userLabel;
}

/**
 * MCP の本文 (get_skill・get_reference) に入れない部品の種類ごとに (src/catalog.ts の ExcludedKind)、
 * ファイルの数を「フックのファイル 4件」の形にする。
 * フックは登録 (いつ・何に動かすか) の数とファイルの数が違うので、ファイルの数だと分かる名前にする。
 */
export function excludedFilesLabel(kind: ExcludedKind, files: number): string {
  const label = excludedKindLabel(kind);
  return `${label.endsWith("ファイル") ? label : `${label}のファイル`} ${formatInt(files)}件`;
}

/**
 * その部品をどう届けるかの句。正本は src/catalog.ts の ROUTE_TEXT (G4 の一覧と同じ文。ここに写さない)。
 * src/catalog.ts が import するのは pure な src/mcp/prep-text.ts だけなので、画面の bundle に入れてよい。
 */
export function viaLabel(via: ExcludedVia): string {
  return ROUTE_TEXT[via];
}

/** この MCP で届かないものの、届け方ごとのまとまり。 */
export interface ExcludedGroup<E> {
  via: ExcludedVia;
  /** ファイルの数の合計 (dir 単位の項目は files、ファイル 1 つの項目は 1)。 */
  files: number;
  /** 種類ごとのファイルの数 (並びは src/catalog.ts の EXCLUDED_KINDS)。 */
  kinds: { kind: ExcludedKind; files: number }[];
  /** 目録に出てきた順の項目。 */
  items: E[];
}

/**
 * 目録の excluded を、届け方ごとにまとめて種類ごとに数える (利用者の画面の「この MCP で届かないもの」)。
 * 届け方の並びは src/catalog.ts の EXCLUDED_VIAS、種類の並びは EXCLUDED_KINDS (管理者の画面の plugin-spec と同じ並び)。
 * 項目の無い届け方・種類は出さない。
 */
export function groupExcluded<E extends { kind: ExcludedKind; via: ExcludedVia; files?: number | undefined }>(
  entries: readonly E[],
): ExcludedGroup<E>[] {
  const out: ExcludedGroup<E>[] = [];
  for (const via of EXCLUDED_VIAS) {
    const items = entries.filter((e) => e.via === via);
    if (items.length === 0) continue;
    const kinds: ExcludedGroup<E>["kinds"] = [];
    for (const kind of EXCLUDED_KINDS) {
      const files = items.reduce((n, e) => (e.kind === kind ? n + (e.files ?? 1) : n), 0);
      if (files > 0) kinds.push({ kind, files });
    }
    out.push({ via, files: kinds.reduce((n, k) => n + k.files, 0), kinds, items });
  }
  return out;
}

/** フックの一覧を、表示のために「いつ (event)・何に (matcher)」の組でまとめる。最初に出た順を保ち、同じ組は数える。 */
export function groupHooks(hooks: readonly { event: string; matcher: string }[]): { event: string; matcher: string; count: number }[] {
  const out: { event: string; matcher: string; count: number }[] = [];
  for (const h of hooks) {
    const same = out.find((o) => o.event === h.event && o.matcher === h.matcher);
    if (same) same.count += 1;
    else out.push({ event: h.event, matcher: h.matcher, count: 1 });
  }
  return out;
}
