// ローカルの試験用アカウント (pnpm db:seed が D1 に入れ、pnpm totp が確認コードを出す)。
//
// ここの password と TOTP の鍵は、ローカルの D1 (wrangler の --local) だけで使う試験用の値。
// 本番は ALLOW_PASSWORD_LOGIN を付けないので password ではログインできず、この表も使わない。

export interface SeedAccount {
  email: string;
  role: "admin" | "member";
  status: "active" | "suspended";
  /**
   * 名前と所属 (管理者が入れる値。架空)。権限を付けてよいかを判断するための 2 項目で、範囲は docs/personal-data.md が正本。
   * null は前からある行 (migration 0004 の前に入った人) の再現で、画面は「未登録」と出す。
   */
  name: string | null;
  org: string | null;
  /** 一度ログインした人 (Better Auth の user と password を作る)。null は許可リストにだけ居る人。 */
  password: string | null;
  /**
   * TOTP の鍵 (Better Auth が作るのと同じ 32 文字の平文)。null は未登録 (初回ログインで登録の画面になる)。
   * 認証アプリへは、この文字列の UTF-8 の bytes を base32 にしたものを入れる (seed/otp.ts)。
   */
  totpPlain: string | null;
  /** 権限を付けるプラグインの slug */
  grants: string[];
  /** 画面で確かめられること (pnpm db:seed の表示と README に使う) */
  purpose: string;
}

export const SEED_ACCOUNTS: SeedAccount[] = [
  {
    email: "admin@example.com",
    name: "青木 葵",
    org: "情報システム部",
    role: "admin",
    status: "active",
    password: "local-admin-pass",
    totpPlain: "LocalSeedAdminTotp00000000000001",
    grants: ["harness-creator", "system-spec-harness"],
    purpose: "管理者。権限・利用者・プラグイン・稼働状況・監査ログの全画面",
  },
  {
    email: "member@example.com",
    name: "石井 誠",
    org: "開発部",
    role: "member",
    status: "active",
    password: "local-member-pass",
    totpPlain: "LocalSeedMemberTotp0000000000002",
    grants: ["harness-creator", "system-spec-harness", "slide-report-generator", "prompt-creator", "dev-graph", "flyer-studio"],
    purpose: "利用者。自分のプラグイン (非公開の flyer-studio は権限があっても出ない)",
  },
  {
    email: "newbie@example.com",
    name: "上田 新",
    org: "開発部",
    role: "member",
    status: "active",
    password: "local-newbie-pass",
    totpPlain: null,
    grants: ["harness-creator", "prompt-creator"],
    purpose: "確認コードが未登録。初回ログインで鍵の登録から始まる",
  },
  {
    email: "nogrant@example.com",
    name: "江口 凛",
    org: "営業部",
    role: "member",
    status: "active",
    password: "local-nogrant-pass",
    totpPlain: "LocalSeedNoGrantTotp000000000003",
    grants: [],
    purpose: "権限が 0 件。自分のプラグインが空の表示",
  },
  {
    email: "suspended@example.com",
    name: "小野 湊",
    org: "外部委託（制作会社）",
    role: "member",
    status: "suspended",
    password: "local-suspended-pass",
    totpPlain: "LocalSeedSuspendTotp000000000004",
    grants: ["harness-creator"],
    purpose: "停止中。ログインすると「利用の許可がありません」",
  },
  // 許可リストにだけ居て、まだ一度もログインしていない人 (一覧の行を増やす)。analyst は名前と所属が未登録の例。
  ...(
    [
      ["designer", "加藤 結衣", "デザイン室"],
      ["planner", "木村 航", "企画部"],
      ["writer", "工藤 遥", "外部委託（制作会社）"],
      ["analyst", null, null],
      ["sales", "斉藤 陽菜", "営業部"],
      ["ops", "清水 悠真", "情報システム部"],
    ] as const
  ).map(
    ([local, name, org], i): SeedAccount => ({
      email: `${local}@example.com`,
      name,
      org,
      role: "member",
      status: "active",
      password: null,
      totpPlain: null,
      grants: [
        ["slide-report-generator", "x-longpost-creator"],
        ["plugin-dev-planner", "system-dev-planner", "dev-graph"],
        ["x-longpost-creator", "guide-doc-generator"],
        ["extract-system-blueprint", "system-spec-harness"],
        ["contract-generator"],
        ["skill-governance-lint", "skill-governance-hooks", "spec-drift-guardian"],
      ][i]!,
      purpose: "許可リストのみ (未ログイン)",
    }),
  ),
];

/** 公開にしておくプラグイン。残りは非公開 (公開の切替は画面から試す)。 */
export const SEED_PUBLISHED = [
  "harness-creator",
  "system-spec-harness",
  "slide-report-generator",
  "prompt-creator",
  "dev-graph",
  "x-longpost-creator",
  "plugin-dev-planner",
  "guide-doc-generator",
  "skill-intake",
];

/** アプリの users.id は email の名前の部分から決める (何度 seed しても同じ id)。 */
export function seedUserId(email: string): string {
  return `u-${email.split("@")[0]}`;
}
