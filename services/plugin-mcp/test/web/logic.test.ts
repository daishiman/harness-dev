// 画面の pure な規則 (web/logic.ts) の試験。DOM も fetch も持たないので、workerd の vitest でそのまま試せる。
// 画面の検査とサーバーの検査は別のファイルにあるので、同じ入力で同じ結論になることもここで確かめる (片方だけ直すずれを止める)。
import { describe, expect, it } from "vitest";
import { PASSWORD_FAILURES } from "../../src/api/account.ts";
import {
  ApiError,
  NAME_MAX as SERVER_NAME_MAX,
  ORG_MAX as SERVER_ORG_MAX,
  normalizeEmail,
  normalizeText,
} from "../../src/api/admin.ts";
import { authOptions } from "../../src/auth/options.ts";
import { PASSWORD_MAX, PASSWORD_MIN } from "../../src/auth/password-policy.ts";
import { AUTH_BASE_PATH, isAuthRouteAllowed } from "../../src/auth/routes.ts";
import { EMAIL_CHANGE_KEEP_DAYS as SERVER_EMAIL_CHANGE_KEEP_DAYS } from "../../src/cron/daily.ts";
import { EMAIL_CHANGE_KEEP_DAYS, explain, NAME_MAX, ORG_MAX } from "../../web/api.ts";
import type { UserRow, Viewer } from "../../web/api.ts";
import app from "../../web/App.tsx?raw";
import {
  ACCOUNT_NAV,
  ACCOUNT_SECTIONS,
  auditWho,
  BOTTOM_TAB_MAX,
  clearFixedPassword,
  emailChangeError,
  emailChangeFieldError,
  hasPasswordErrors,
  loginLabel,
  matchesQuery,
  myPluginPath,
  mySlugFromPath,
  NAV_STORAGE_KEY,
  navFor,
  navScreenOf,
  NO_PASSWORD_ERRORS,
  normalizeNewEmail,
  PASSWORD_RULE,
  parseNavState,
  passwordErrors,
  passwordFieldError,
  personLabel,
  pluginPath,
  pluginSlugFromPath,
  profileTextError,
  resolveScreen,
  serviceName,
  setKeys,
  sortUsers,
  splitBottomTabs,
  splitByInitial,
  totpResetAvailability,
  userActions,
} from "../../web/logic.ts";
import account from "../../web/screens/Account.tsx?raw";
import login from "../../web/screens/Login.tsx?raw";

const viewer = (role: Viewer["role"], mfa = true): Viewer => ({
  email: `${role}@example.test`,
  role,
  mfa,
  twoFactorEnabled: mfa,
  hasPassword: true,
});

const user = (over: Partial<UserRow>): UserRow => ({
  id: "u-1",
  email: "a@example.test",
  name: null,
  org: null,
  status: "active",
  role: "member",
  createdAt: 0,
  signedIn: false,
  totp: false,
  ...over,
});

describe("resolveScreen: URL と画面の対応", () => {
  it("TOTP まで済んでいない人は、どの URL でもログインの画面 (URL は変えない)", () => {
    expect(resolveScreen("/users", null)).toEqual({ screen: "login", replace: null });
    expect(resolveScreen("/users", viewer("admin", false))).toEqual({ screen: "login", replace: null });
  });

  it("member は /my だけ。他の URL は /my に置き換える", () => {
    expect(resolveScreen("/my", viewer("member"))).toEqual({ screen: "my", replace: null });
    expect(resolveScreen("/users", viewer("member"))).toEqual({ screen: "my", replace: "/my" });
    expect(resolveScreen("/plugins/harness-creator", viewer("member"))).toEqual({ screen: "my", replace: "/my" });
  });

  it("管理者: プラグインの詳細はそのまま。前の /plugins と知らない URL は / に置き換える", () => {
    const a = viewer("admin");
    expect(resolveScreen("/", a)).toEqual({ screen: "plugins", replace: null });
    expect(resolveScreen("/plugins/harness-creator", a)).toEqual({ screen: "plugins", replace: null });
    expect(resolveScreen("/plugins", a)).toEqual({ screen: "plugins", replace: "/" });
    expect(resolveScreen("/plugins/NOT VALID", a)).toEqual({ screen: "plugins", replace: "/" });
    expect(resolveScreen("/no-such-screen", a)).toEqual({ screen: "plugins", replace: "/" });
    expect(resolveScreen("/users", a)).toEqual({ screen: "users", replace: null });
    expect(resolveScreen("/audit", a)).toEqual({ screen: "audit", replace: null });
  });

  it("使い方 (/guide) と、プラグイン 1 つの使い方 (/my/<slug>) は、どちらの役割でも開ける", () => {
    for (const role of ["admin", "member"] as const) {
      expect(resolveScreen("/guide", viewer(role))).toEqual({ screen: "guide", replace: null });
      expect(resolveScreen("/my/harness-creator", viewer(role))).toEqual({ screen: "plugin-guide", replace: null });
      expect(resolveScreen("/my/harness-creator/", viewer(role))).toEqual({ screen: "plugin-guide", replace: null });
    }
    // 形の合わない slug は、member なら /my、管理者なら / に置き換える (目録に問い合わせない)
    expect(resolveScreen("/my/NOT VALID", viewer("member"))).toEqual({ screen: "my", replace: "/my" });
    expect(resolveScreen("/my/a/b", viewer("member"))).toEqual({ screen: "my", replace: "/my" });
    expect(resolveScreen("/my/NOT VALID", viewer("admin"))).toEqual({ screen: "plugins", replace: "/" });
    expect(resolveScreen("/guide", null)).toEqual({ screen: "login", replace: null });
  });

  it("済んだ人が /login を開いたら、ホームへ置き換える", () => {
    expect(resolveScreen("/login", viewer("admin"))).toEqual({ screen: "plugins", replace: "/" });
    expect(resolveScreen("/login", viewer("member"))).toEqual({ screen: "my", replace: "/my" });
  });
});

describe("ナビ: 使い方は全員に出し、プラグイン 1 つの使い方では「自分のプラグイン」を示す", () => {
  it("どちらの役割のナビにも、使い方 (/guide) がある", () => {
    for (const role of ["admin", "member"] as const) {
      expect(navFor(role).map((n) => n.path)).toContain("/guide");
      expect(navFor(role).map((n) => n.path)).toContain("/my");
    }
    expect(navFor("member").map((n) => n.screen)).toEqual(["my", "guide", "account"]);
  });

  it("アカウントの設定は、どちらの役割のナビにも最後にあり、どちらの役割でも開ける", () => {
    for (const role of ["admin", "member"] as const) {
      expect(navFor(role).at(-1)).toEqual({ screen: "account", path: "/account", label: "アカウントの設定" });
      expect(resolveScreen("/account", viewer(role))).toEqual({ screen: "account", replace: null });
    }
    // 確認コードまで済んでいない人は、ほかの画面と同じくログインの画面
    expect(resolveScreen("/account", viewer("member", false))).toEqual({ screen: "login", replace: null });
    expect(resolveScreen("/account", null)).toEqual({ screen: "login", replace: null });
  });

  it("アカウントの設定は、ナビ・ヘッダーのメニュー・画面の題が、同じ名前 (ACCOUNT_NAV.label) を使う", () => {
    expect(ACCOUNT_NAV.label).toBe("アカウントの設定");
    // メニューの項目と題は名前を書かず、ACCOUNT_NAV から出す
    expect(app).toContain("{ACCOUNT_NAV.label}");
    expect(app).toContain("navigate(ACCOUNT_NAV.path)");
    expect(account).toContain('<h1 className="page-title">{ACCOUNT_NAV.label}</h1>');
    for (const [name, src] of [["App", app], ["Account", account]] as const) {
      expect(src, name).not.toMatch(/>\s*アカウントの設定\s*</);
      expect(src, name).not.toContain('"/account"');
    }
  });

  it("plugin-guide のときは my を示す。ほかはそのまま", () => {
    expect(navScreenOf("plugin-guide")).toBe("my");
    expect(navScreenOf("guide")).toBe("guide");
    expect(navScreenOf("plugins")).toBe("plugins");
  });

  it("下のタブは、管理者の 7 項目を 4 つと「その他」に分け、項目を落とさず並びも変えない", () => {
    const admin = splitBottomTabs(navFor("admin"));
    expect(admin.primary.length).toBe(BOTTOM_TAB_MAX - 1);
    expect(admin.primary.map((n) => n.screen)).toEqual(["plugins", "users", "usage", "audit"]);
    expect(admin.more.map((n) => n.screen)).toEqual(["my", "guide", "account"]);
    expect([...admin.primary, ...admin.more]).toEqual([...navFor("admin")]);
  });

  it("下のタブは、上限に収まる利用者のナビ (3 項目) を畳まない", () => {
    const member = splitBottomTabs(navFor("member"));
    expect(member.primary).toEqual(navFor("member"));
    expect(member.more).toEqual([]);
    // ちょうど上限なら全部を並べ、1 つ超えたら「その他」を作る
    const five = navFor("admin").slice(0, BOTTOM_TAB_MAX);
    expect(splitBottomTabs(five).more).toEqual([]);
    expect(splitBottomTabs(navFor("admin").slice(0, BOTTOM_TAB_MAX + 1)).more.length).toBe(2);
  });

  it("mySlugFromPath / myPluginPath は往復する", () => {
    expect(mySlugFromPath("/my/harness-creator")).toBe("harness-creator");
    expect(mySlugFromPath("/my/Upper")).toBeNull();
    expect(mySlugFromPath("/my/a%2Fb")).toBeNull();
    expect(mySlugFromPath("/my")).toBeNull();
    expect(mySlugFromPath("/plugins/harness-creator")).toBeNull();
    expect(mySlugFromPath(myPluginPath("x-y-1"))).toBe("x-y-1");
  });
});

describe("サービス名: 管理の権限を持たない人に「管理」の語を見せない", () => {
  it("管理者は「Plugin MCP 管理」、member とログインの前は「Plugin MCP」", () => {
    expect(serviceName("admin")).toBe("Plugin MCP 管理");
    expect(serviceName("member")).toBe("Plugin MCP");
    expect(serviceName(null)).toBe("Plugin MCP");
    expect(serviceName("member")).not.toContain("管理");
  });

  it("ヘッダー・ブラウザのタブの題・ログインの題は serviceName から出し、名前を書かない", () => {
    expect(app).toContain("{serviceName(viewer.role)}");
    expect(app).toContain("document.title = serviceName(role);");
    expect(login).toContain("{serviceName(viewer === null ? null : viewer.role)}");
    for (const [name, src] of [["App", app], ["Login", login]] as const) {
      expect(src, name).not.toMatch(/>\s*Plugin MCP 管理\s*</);
    }
  });

  it("ヘッダーは左から、ナビの開閉・サービス名・アカウントのメニューの順", () => {
    const header = app.slice(app.indexOf('<header className="app-header">'), app.indexOf("</header>"));
    const at = ["nav-toggle", 'className="app-name"', "<AccountMenu"].map((k) => header.indexOf(k));
    expect(at.every((i) => i >= 0)).toBe(true);
    expect([...at].sort((a, b) => a - b)).toEqual(at);
  });
});

describe("アカウントの設定の目次", () => {
  const sections = Object.values(ACCOUNT_SECTIONS);

  it("6 節で、id は重ならず、どれも account- で始まる", () => {
    expect(sections.length).toBe(6);
    expect(new Set(sections.map((s) => s.id)).size).toBe(sections.length);
    for (const s of sections) expect(s.id).toMatch(/^account-[a-z]+$/);
  });

  it("画面は、見出しと目次の両方を ACCOUNT_SECTIONS から出し、見出しは目次と同じ順に並ぶ", () => {
    expect(account).toContain("<SectionToc sections={Object.values(ACCOUNT_SECTIONS)} />");
    const at = Object.keys(ACCOUNT_SECTIONS).map((k) => account.indexOf(`<SectionHeading section={ACCOUNT_SECTIONS.${k}}`));
    expect(at.every((i) => i >= 0)).toBe(true);
    expect([...at].sort((a, b) => a - b)).toEqual(at);
    // 目次は題の直後 (最初の見出しより前) に置く
    expect(account.indexOf("<SectionToc")).toBeLessThan(Math.min(...at));
    // 見出しの id と名前を画面に書かない (目次とずれる元になる)
    for (const s of sections) {
      expect(account, s.id).not.toContain(`id="${s.id}"`);
      expect(account, s.title).not.toMatch(new RegExp(`>\\s*${s.title}\\s*<`));
    }
  });

  it("目次は折りたためる (details) 形で、狭い画面の境は ui.tsx の NARROW_MAX", () => {
    expect(account).toContain('<details className="disclosure" open={open}');
    expect(account).toContain("matchMedia(`(max-width: ${NARROW_MAX}px)`)");
    expect(account).toContain("href={`#${s.id}`}");
  });
});

describe("pluginSlugFromPath / pluginPath", () => {
  it("目録の slug の形だけを通す", () => {
    expect(pluginSlugFromPath("/plugins/harness-creator")).toBe("harness-creator");
    expect(pluginSlugFromPath("/plugins/harness-creator/")).toBe("harness-creator");
    expect(pluginSlugFromPath("/plugins/x-y-1")).toBe("x-y-1");
    // API (src/api/app.ts) と同じ形だけ: 点・下線・65 文字以上・先頭の - は、目録に問い合わせる前に捨てる
    expect(pluginSlugFromPath("/plugins/x.y")).toBeNull();
    expect(pluginSlugFromPath("/plugins/x_y")).toBeNull();
    expect(pluginSlugFromPath("/plugins/-x")).toBeNull();
    expect(pluginSlugFromPath(`/plugins/${"a".repeat(64)}`)).toBe("a".repeat(64));
    expect(pluginSlugFromPath(`/plugins/${"a".repeat(65)}`)).toBeNull();
    expect(pluginSlugFromPath("/plugins/Upper")).toBeNull();
    expect(pluginSlugFromPath("/plugins/a%2Fb")).toBeNull();
    expect(pluginSlugFromPath("/plugins/%E0%A4%A")).toBeNull();
    expect(pluginSlugFromPath("/plugins/a/b")).toBeNull();
    expect(pluginSlugFromPath("/plugins/")).toBeNull();
    expect(pluginSlugFromPath("/users")).toBeNull();
  });

  it("pluginPath は pluginSlugFromPath で元に戻る。null は一覧", () => {
    expect(pluginPath(null)).toBe("/");
    expect(pluginSlugFromPath(pluginPath("harness-creator"))).toBe("harness-creator");
  });
});

describe("人の並びと呼び方", () => {
  it("所属 → 名前 → メールアドレスの順。未登録は後ろ", () => {
    const rows = [
      user({ id: "1", email: "z@x.test", name: null, org: null }),
      user({ id: "2", email: "b@x.test", name: "石井 誠", org: "開発部" }),
      user({ id: "3", email: "a@x.test", name: null, org: "開発部" }),
      user({ id: "4", email: "c@x.test", name: "上田 新", org: "開発部" }),
      user({ id: "5", email: "d@x.test", name: "江口 凛", org: "営業部" }),
    ];
    const sorted = sortUsers(rows).map((u) => u.id);
    // 所属が同じ人がまとまり、所属の無い人は最後。同じ所属で名前の無い人は、その所属の最後
    expect(sorted.at(-1)).toBe("1");
    const dev = sorted.filter((id) => ["2", "3", "4"].includes(id));
    expect(dev.at(-1)).toBe("3");
    expect(rows.map((u) => u.id)).toEqual(["1", "2", "3", "4", "5"]); // 元の配列は変えない
  });

  it("personLabel は名前、無ければメールアドレス", () => {
    expect(personLabel({ name: "石井 誠", email: "m@x.test" })).toBe("石井 誠");
    expect(personLabel({ name: null, email: "m@x.test" })).toBe("m@x.test");
  });

  it("auditWho は、番号の無い記録・消えた利用者・名前の有無を分ける", () => {
    expect(auditWho({ userId: null, email: null, name: null })).toEqual({ main: "利用者なし", sub: null });
    expect(auditWho({ userId: "u-1", email: null, name: null })).toEqual({ main: "削除された利用者", sub: null });
    expect(auditWho({ userId: "u-1", email: "m@x.test", name: null })).toEqual({ main: "m@x.test", sub: null });
    expect(auditWho({ userId: "u-1", email: "m@x.test", name: "石井 誠" })).toEqual({ main: "石井 誠", sub: "m@x.test" });
  });
});

describe("検索と、付いているものの分け方", () => {
  it("matchesQuery は全角英数・大文字小文字をそろえ、null の欄を飛ばす。空の語はすべてに当たる", () => {
    expect(matchesQuery(["Harness Creator", null], "ｈａｒｎｅｓｓ")).toBe(true);
    expect(matchesQuery(["石井 誠", "開発部"], " 開発 ")).toBe(true);
    expect(matchesQuery([null, "営業部"], "開発")).toBe(false);
    expect(matchesQuery([null], "   ")).toBe(true);
  });

  it("splitByInitial は元の並びを保って 2 つに分ける", () => {
    const r = splitByInitial([1, 2, 3, 4, 5], (n) => n % 2 === 1);
    expect(r).toEqual({ initial: [1, 3, 5], rest: [2, 4] });
  });

  it("setKeys は新しい集合を返し、元を変えない", () => {
    const base = new Set(["a", "b"]);
    expect([...setKeys(base, ["c", "a"], true)].sort()).toEqual(["a", "b", "c"]);
    expect([...setKeys(base, ["a", "x"], false)]).toEqual(["b"]);
    expect([...base]).toEqual(["a", "b"]);
  });
});

describe("利用者の操作を出すか", () => {
  it("管理者の行は、停止・削除・確認コードの再設定を出さず、理由を出す", () => {
    expect(userActions(user({ role: "admin" }))).toEqual({ allowed: false, reason: "管理者は停止・削除できません" });
    expect(totpResetAvailability(user({ role: "admin", totp: true }))).toEqual({ allowed: false, reason: "管理者の確認コードはここでは再設定できません" });
  });

  it("確認コードが未登録の人は、再設定するものが無い", () => {
    expect(totpResetAvailability(user({ totp: false }))).toEqual({ allowed: false, reason: "確認コードはまだ登録されていません" });
    expect(totpResetAvailability(user({ totp: true }))).toEqual({ allowed: true, reason: null });
    expect(userActions(user({}))).toEqual({ allowed: true, reason: null });
  });
});

describe("名前と所属の検査: 画面とサーバーで同じ結論", () => {
  it("上限の数は画面とサーバーで同じ", () => {
    expect(NAME_MAX).toBe(SERVER_NAME_MAX);
    expect(ORG_MAX).toBe(SERVER_ORG_MAX);
  });

  const serverAccepts = (raw: string, max: number): boolean => {
    try {
      normalizeText(raw, max, "invalid_name");
      return true;
    } catch (e) {
      if (e instanceof ApiError) return false;
      throw e;
    }
  };

  const cases: [label: string, raw: string][] = [
    ["ふつう", "石井 誠"],
    ["前後と続く空白 (全角を含む)", " 石井　　誠 "],
    ["空", ""],
    ["空白だけ", " 　 "],
    ["タブ", "石井\t誠"],
    ["改行", "石井\n誠"],
    ["DEL", "石井\u007f"],
    ["ちょうど上限", "あ".repeat(60)],
    ["上限を 1 つ超える", "あ".repeat(61)],
    ["空白をまとめると上限に収まる", `${"あ".repeat(30)}      ${"い".repeat(29)}`],
    ["サロゲートペアは 1 字と数える", "𠮷".repeat(60)],
    ["サロゲートペアで上限を超える", "𠮷".repeat(61)],
  ];

  it.each(cases)("%s", (_, raw) => {
    const screenOk = profileTextError(raw, NAME_MAX, "名前") === null;
    expect(screenOk).toBe(serverAccepts(raw, SERVER_NAME_MAX));
  });

  it("拒む理由は、何をすれば直るかを言う", () => {
    expect(profileTextError("", NAME_MAX, "名前")).toBe("名前を入力してください。");
    expect(profileTextError("a\tb", ORG_MAX, "所属")).toBe("所属にタブや改行は使えません。消してから入力し直してください。");
    expect(profileTextError("あ".repeat(81), ORG_MAX, "所属")).toBe("所属は80文字までです。短くしてから入力し直してください。");
  });
});

describe("パスワードの欄: 画面の検査とサーバーの誤りの振り分け", () => {
  const ok = (next: string) => ({ current: "now-password", next, confirm: next });
  const nextError = (n: number) => passwordErrors(ok("x".repeat(n))).next;

  it("長さの決まりは password-policy.ts の値で、Better Auth にも同じ値を渡している", () => {
    expect(PASSWORD_RULE).toBe(`${PASSWORD_MIN}〜${PASSWORD_MAX} 文字`);
    const o = authOptions({
      database: undefined,
      secret: "s".repeat(32),
      baseURL: "http://localhost",
      allowPassword: true,
      isAllowed: async () => true,
      markMfa: async () => {},
    });
    expect(o.emailAndPassword).toMatchObject({ minPasswordLength: PASSWORD_MIN, maxPasswordLength: PASSWORD_MAX });
    // Better Auth の /change-password は HTTP から使わせない (確認コードの検査と監査を通らないため)。
    // 塞ぐのは src/auth/routes.ts の一覧 (allowlist) で、一覧の全体は test/api/auth-routes.test.ts が確かめる
    expect(isAuthRouteAllowed("POST", `${AUTH_BASE_PATH}/change-password`)).toBe(false);
  });

  it("境目: 決まりの下限と上限は通り、1 つ外れると誤り", () => {
    expect(passwordErrors(ok("x".repeat(PASSWORD_MIN)))).toEqual(NO_PASSWORD_ERRORS);
    expect(hasPasswordErrors(passwordErrors(ok("x".repeat(PASSWORD_MIN))))).toBe(false);
    expect(nextError(PASSWORD_MAX)).toBeNull();
    expect(nextError(PASSWORD_MIN - 1)).toBe(`新しいパスワードが短すぎます。${PASSWORD_MIN} 文字以上にしてください。`);
    expect(nextError(PASSWORD_MAX + 1)).toBe(`新しいパスワードが長すぎます。${PASSWORD_MAX} 文字までにしてください。`);
    expect(nextError(0)).toBe("新しいパスワードを入力してください。");
  });

  it("長さは Better Auth と同じ UTF-16 の単位で数え、空白も削らずに数える (名前と所属の数え方とは違う)", () => {
    // 絵文字 4 つは UTF-16 で 8 単位なので、下限に届く (名前なら 4 字と数える)
    expect(passwordErrors(ok("😀".repeat(PASSWORD_MIN / 2))).next).toBeNull();
    expect(passwordErrors(ok(" ".repeat(PASSWORD_MIN))).next).toBeNull();
    expect(passwordErrors(ok(` ${"x".repeat(PASSWORD_MIN - 2)} `)).next).toBeNull();
  });

  it("今が空・確認が空・確認が合わないときは、その欄に直し方を出す", () => {
    const e = passwordErrors({ current: "", next: "x".repeat(PASSWORD_MIN), confirm: "" });
    expect(e).toEqual({
      current: "今のパスワードを入力してください。",
      next: null,
      confirm: "確認のため、新しいパスワードをもう一度入力してください。",
    });
    expect(passwordErrors({ current: "c", next: "x".repeat(PASSWORD_MIN), confirm: "y".repeat(PASSWORD_MIN) }).confirm).toBe(
      "新しいパスワードと合いません。同じものをもう一度入力してください。",
    );
  });

  it("直った欄の誤りだけを消す。新しいパスワードを直したら、確認の欄も見直す", () => {
    const before = { current: "", next: "short", confirm: "other-password" };
    const e0 = passwordErrors(before);
    expect(e0.current).not.toBeNull();
    expect(e0.next).not.toBeNull();
    expect(e0.confirm).not.toBeNull();
    // 今の欄を直しても、ほかの欄の誤りは残る
    expect(clearFixedPassword(e0, { ...before, current: "c" }, "current")).toEqual({ ...e0, current: null });
    // 新しいパスワードを確認と同じにすると、両方の誤りが消える
    expect(clearFixedPassword(e0, { ...before, next: "other-password" }, "next")).toEqual({ ...e0, next: null, confirm: null });
    // 誤りの無かった欄に、入力の途中で新しい誤りは出さない
    expect(clearFixedPassword(NO_PASSWORD_ERRORS, { current: "", next: "", confirm: "" }, "next")).toEqual(NO_PASSWORD_ERRORS);
  });

  it("サーバーの 400 の code は、すべて欄に振り分けられる。それ以外は欄の誤りにしない", () => {
    for (const [from, f] of Object.entries(PASSWORD_FAILURES)) {
      const field = passwordFieldError(f.code);
      if (f.status === 400) expect(field, `${from} → ${f.code}`).not.toBeNull();
      else expect(field, `${from} → ${f.code}`).toBeNull();
    }
    expect(passwordFieldError("wrong_password")).toEqual({
      current: "今のパスワードが違います。いまログインに使っているパスワードを入力し直してください。",
    });
    // 送る前の検査と、サーバーから返った誤りで同じ文を出す
    expect(passwordFieldError("password_too_short")).toEqual({ next: nextError(PASSWORD_MIN - 1) });
    expect(passwordFieldError("password_too_long")).toEqual({ next: nextError(PASSWORD_MAX + 1) });
    expect(passwordFieldError("mfa_required")).toBeNull();
    // 欄に出さない no_password は、トーストの文 (explain) で Google の画面へ案内する
    expect(explain(409, "no_password")).toEqual({
      message: "このアカウントはパスワードを使っていません。",
      next: "Google でログインしている人は、Google のアカウントの画面でパスワードを変えてください。",
    });
  });

  it("ログインの方法の呼び名", () => {
    expect(loginLabel("google")).toBe("Google");
    expect(loginLabel("password")).toBe("メールアドレスとパスワード");
  });
});

describe("メールアドレスの変更の申請: 画面の検査とサーバーの誤りの振り分け", () => {
  const current = "member@example.com";

  it("申請を残す日数は、画面の案内と Cron で同じ", () => {
    expect(EMAIL_CHANGE_KEEP_DAYS).toBe(SERVER_EMAIL_CHANGE_KEEP_DAYS);
  });

  const serverAccepts = (raw: string): boolean => {
    try {
      normalizeEmail(raw);
      return true;
    } catch (e) {
      if (e instanceof ApiError) return false;
      throw e;
    }
  };

  const shapes: [label: string, raw: string][] = [
    ["ふつう", "hana.yamamoto@example.com"],
    ["前後の空白", "  hana@example.com "],
    ["大文字", "Hana@Example.COM"],
    ["空", ""],
    ["空白だけ", "   "],
    ["@ が無い", "hana.example.com"],
    ["ドメインに点が無い", "hana@example"],
    ["途中に空白", "hana yamamoto@example.com"],
    ["@ が 2 つ", "hana@@example.com"],
    ["ちょうど上限の 254 文字", `${"a".repeat(242)}@example.com`],
    ["上限を 1 つ超える", `${"a".repeat(243)}@example.com`],
  ];

  it.each(shapes)("形の判定は画面とサーバーで同じ結論: %s", (_, raw) => {
    const screenOk = emailChangeError(raw, current) === null;
    expect(screenOk).toBe(serverAccepts(raw));
  });

  it("今と同じかは、空白と大文字小文字をそろえてから比べる (サーバーの same_email と同じ)", () => {
    const same = "今と同じメールアドレスです。新しいメールアドレスを入力してください。";
    expect(emailChangeError(" Member@Example.com ", current)).toBe(same);
    expect(emailChangeError("member@example.com", "MEMBER@example.com")).toBe(same);
    expect(normalizeNewEmail(" Hana@Example.COM ")).toBe(normalizeEmail(" Hana@Example.COM "));
  });

  it("拒む理由は、何をすれば直るかを言う", () => {
    expect(emailChangeError("", current)).toBe("新しいメールアドレスを入力してください。");
    expect(emailChangeError("hana@example", current)).toBe(
      "メールアドレスの形になっていません。「名前@ドメイン」の形で入力してください。",
    );
  });

  it("入力を直せば通る誤りは欄へ、それ以外は欄の誤りにしない", () => {
    // 送る前の検査と、サーバーから返った誤りで同じ文を出す
    expect(emailChangeFieldError("invalid_email")).toBe(emailChangeError("hana@example", current));
    expect(emailChangeFieldError("same_email")).toBe(emailChangeError(current, current));
    expect(emailChangeFieldError("exists")).toBe(
      "このメールアドレスは、もう登録されているので申請できません。打ち間違いがなければ、管理者に伝えてください。",
    );
    expect(emailChangeFieldError("taken")).toBe(
      "このメールアドレスは、ほかの人が変更を申請しています。打ち間違いがなければ、管理者に伝えてください。",
    );
    for (const code of ["mfa_required", "unauthenticated", "not_found", "request_changed", "fixture_read_only"]) {
      expect(emailChangeFieldError(code), code).toBeNull();
    }
  });

  it("申請と承認の新しい code は、一般の文ではなく、その場の直し方を言う", () => {
    const generic = explain(400, "");
    for (const [status, code] of [
      [400, "same_email"],
      [409, "taken"],
      [409, "request_changed"],
    ] as const) {
      expect(explain(status, code).message, code).not.toBe(generic.message);
    }
    expect(explain(409, "request_changed").next).toBe("一覧を読み込み直して、今の申請を確かめてください。");
  });
});

describe("横のナビの開け閉め (localStorage の plugin-mcp.nav)", () => {
  it("key は決まった名前", () => {
    expect(NAV_STORAGE_KEY).toBe("plugin-mcp.nav");
  });

  it("closed だけを閉じた形と読み、無い値・壊れた値は開いた形にする", () => {
    expect(parseNavState("closed")).toBe("closed");
    expect(parseNavState("open")).toBe("open");
    for (const raw of [null, undefined, "", "CLOSED", "{\"nav\":\"closed\"}", "1"]) expect(parseNavState(raw)).toBe("open");
  });
});
