// 管理 UI の骨格 (T08)。session を読み、URL を画面に振り分ける。
//
// 判定は持たない: 誰が何を見られるかは Worker の /api/session と各 API が決め、
// ここは返ってきた viewer に合わせて画面とナビを出し分けるだけ (logic.ts の resolveScreen)。
// 狭い画面 (639px 以下) は side-nav を隠し、body 直下の bottom-tabs に切り替える (キットの CSS)。
// 下のタブに並べきれないときは、最後の枠を「その他」(残りの画面を開くメニュー) にする (数の上限は logic.ts の splitBottomTabs)。
// ヘッダーは左から、side-nav の開閉・サービス名・アカウントのメニュー (アカウントの設定・ログアウト) の順に並べる。
// サービス名は役割で変える (member に「管理」の語を見せない。logic.ts の serviceName)。
// side-nav の開閉はこの端末の localStorage にだけ残す (D1 や KV には書かない)。

import { useCallback, useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api, auth } from "./api.ts";
import type { SessionInfo, Viewer } from "./api.ts";
import { ACCOUNT_NAV, NAV_STORAGE_KEY, homePath, navFor, navScreenOf, parseNavState, resolveScreen, serviceName, splitBottomTabs } from "./logic.ts";
import type { NavItem, NavState, Screen } from "./logic.ts";
import { Account } from "./screens/Account.tsx";
import { Audit } from "./screens/Audit.tsx";
import { Guide } from "./screens/Guide.tsx";
import { Login } from "./screens/Login.tsx";
import { MyPlugins } from "./screens/MyPlugins.tsx";
import { PluginGuide } from "./screens/PluginGuide.tsx";
import { PluginsHome } from "./screens/PluginsHome.tsx";
import { Usage } from "./screens/Usage.tsx";
import { Users } from "./screens/Users.tsx";
import { LoadFailed, Loading, PopMenu, ToastProvider } from "./ui.tsx";
import type { NavigateOptions, ScreenProps } from "./ui.tsx";

type Boot =
  | { state: "loading" }
  | { state: "failed"; error: unknown }
  | { state: "ready"; session: SessionInfo; hasAuthSession: boolean };

const SCREENS: Record<Exclude<Screen, "login">, (p: ScreenProps) => React.JSX.Element> = {
  plugins: PluginsHome,
  users: Users,
  usage: Usage,
  audit: Audit,
  my: MyPlugins,
  "plugin-guide": PluginGuide,
  guide: Guide,
  account: Account,
};

/** side-nav の id (開閉のボタンの aria-controls が指す)。 */
const SIDE_NAV_ID = "side-nav";

/** 保存できない環境 (private window・保存を止めたブラウザ) では読めないので、開いた形にする。 */
function readNavState(): NavState {
  try {
    return parseNavState(localStorage.getItem(NAV_STORAGE_KEY));
  } catch {
    return "open";
  }
}

function saveNavState(next: NavState): void {
  try {
    localStorage.setItem(NAV_STORAGE_KEY, next);
  } catch {
    // 保存できない環境では、この画面を開いている間だけ覚える
  }
}

export function App() {
  return (
    <ToastProvider>
      <Shell />
    </ToastProvider>
  );
}

function Shell() {
  const [boot, setBoot] = useState<Boot>({ state: "loading" });
  const [path, setPath] = useState(() => (typeof location === "undefined" ? "/" : location.pathname));
  const [navState, setNavState] = useState<NavState>(readNavState);

  const refresh = useCallback(async () => {
    try {
      const [session, raw] = await Promise.all([api.session(), auth.getSession()]);
      setBoot({ state: "ready", session, hasAuthSession: raw !== null });
    } catch (error) {
      setBoot({ state: "failed", error });
    }
  }, []);

  useEffect(() => {
    void refresh();
    const onPop = () => setPath(location.pathname);
    addEventListener("popstate", onPop);
    return () => removeEventListener("popstate", onPop);
  }, [refresh]);

  const navigate = useCallback((to: string, opts: NavigateOptions = {}) => {
    if (to !== location.pathname) {
      if (opts.replace === true) history.replaceState(null, "", to);
      else history.pushState(null, "", to);
    }
    setPath(to);
    if (opts.keepScroll !== true) scrollTo(0, 0);
  }, []);

  const viewer = boot.state === "ready" ? boot.session.viewer : null;
  const resolved = resolveScreen(path, viewer);

  // ブラウザのタブの題も、ヘッダーと同じサービス名にする (index.html の title は読み込むまでの間だけ出る)
  const role = viewer === null ? null : viewer.role;
  useEffect(() => {
    document.title = serviceName(role);
  }, [role]);

  // 振り分けで URL を直すとき (member が管理の URL を開いた等) は、履歴を増やさずに置き換える
  useEffect(() => {
    if (boot.state === "ready" && resolved.replace !== null && resolved.replace !== location.pathname) {
      history.replaceState(null, "", resolved.replace);
      setPath(resolved.replace);
    }
  }, [boot.state, resolved.replace]);

  if (boot.state === "loading") {
    return (
      <main className="boot">
        <Loading />
      </main>
    );
  }
  if (boot.state === "failed") {
    return (
      <main className="boot">
        <LoadFailed error={boot.error} onRetry={() => void refresh()} />
      </main>
    );
  }
  if (viewer === null || resolved.screen === "login") {
    return (
      <main className="boot">
        <Login session={boot.session} hasAuthSession={boot.hasAuthSession} refresh={refresh} />
      </main>
    );
  }

  const Screen = SCREENS[resolved.screen];
  const nav = navFor(viewer.role);
  const signOut = async () => {
    try {
      await auth.signOut();
    } finally {
      history.replaceState(null, "", "/login");
      setPath("/login");
      void refresh();
    }
  };

  const toggleNav = () => {
    const next: NavState = navState === "open" ? "closed" : "open";
    setNavState(next);
    saveNavState(next);
  };

  return (
    <>
      <header className="app-header">
        <button
          type="button"
          className="btn btn-tertiary nav-toggle"
          aria-controls={SIDE_NAV_ID}
          aria-expanded={navState === "open"}
          aria-label={navState === "open" ? "画面の切り替えを閉じる" : "画面の切り替えを開く"}
          title={navState === "open" ? "画面の切り替えを閉じる" : "画面の切り替えを開く"}
          onClick={toggleNav}
        >
          <svg className="header-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        {/* サービス名はホームへ戻るボタン (キットの必須の仕様)。ホームは役割で決まる homePath で、nav の先頭の項目と同じ画面になる。
            「nav の先頭へ移る」ではなく「ホームへ戻る」として持つので、nav の並びを変えても行き先は変わらない */}
        <button type="button" className="app-name" onClick={() => navigate(homePath(viewer.role))}>
          {serviceName(viewer.role)}
        </button>
        <AccountMenu viewer={viewer} navigate={navigate} signOut={signOut} />
      </header>
      <div className="app-shell" data-nav={navState}>
        <nav className="side-nav" id={SIDE_NAV_ID} aria-label="画面の切り替え">
          <NavButtons items={nav} current={navScreenOf(resolved.screen)} navigate={navigate} />
        </nav>
        <main>
          <Screen viewer={viewer} path={path} navigate={navigate} refreshSession={refresh} />
        </main>
      </div>
      <BottomTabs items={nav} current={navScreenOf(resolved.screen)} navigate={navigate} />
    </>
  );
}

/**
 * 右上のアカウントのメニュー。開くと、誰でログインしているか・アカウントの設定・ログアウトが出る。
 * 項目は 2 つだけなので、矢印キーで動く menu ではなく、開閉のボタン (disclosure) にする (Tab で項目へ進む)。
 * 外側を押す・ESC・項目を選ぶ、のどれでも閉じる。639px 以下では、ボタンの中のメールアドレスを隠して icon だけにする。
 */
function AccountMenu({ viewer, navigate, signOut }: { viewer: Viewer; navigate: (p: string, o?: NavigateOptions) => void; signOut: () => Promise<void> }) {
  const panelId = useId();
  const [open, setOpen] = useState(false);
  const wrap = useRef<HTMLDivElement | null>(null);
  const button = useRef<HTMLButtonElement | null>(null);
  const role = viewer.role === "admin" ? "管理者" : "利用者";

  useEffect(() => {
    if (!open) return;
    const onDown = (e: PointerEvent) => {
      if (e.target instanceof Node && wrap.current?.contains(e.target) !== true) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      button.current?.focus();
    };
    document.addEventListener("pointerdown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div className="app-header-end account-menu" ref={wrap}>
      <button
        type="button"
        ref={button}
        className="btn btn-tertiary account-menu-button"
        aria-expanded={open}
        aria-controls={panelId}
        aria-label={`アカウントのメニュー (${viewer.email}・${role})`}
        onClick={() => setOpen((o) => !o)}
      >
        <svg className="header-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
          <circle cx="12" cy="8" r="4" />
          <path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7" />
        </svg>
        <span className="account-menu-label" data-aidd-copy="value">
          {viewer.email}
        </span>
      </button>
      {open ? (
        <div className="account-menu-panel" id={panelId}>
          <p className="account-menu-who" data-aidd-copy="value">
            {viewer.email}
          </p>
          <p className="account-menu-role" data-aidd-copy="status">
            {role}としてログインしています
          </p>
          <button
            type="button"
            className="account-menu-item"
            onClick={() => {
              setOpen(false);
              navigate(ACCOUNT_NAV.path);
            }}
          >
            {ACCOUNT_NAV.label}
          </button>
          <button
            type="button"
            className="account-menu-item"
            onClick={() => {
              setOpen(false);
              void signOut();
            }}
          >
            ログアウト
          </button>
        </div>
      ) : null}
    </div>
  );
}

function NavButtons({ items, current, navigate }: { items: readonly NavItem[]; current: Screen; navigate: (p: string, o?: NavigateOptions) => void }) {
  return (
    <>
      {items.map((n) => (
        <button
          key={n.screen}
          type="button"
          aria-current={n.screen === current ? "page" : undefined}
          onClick={() => navigate(n.path)}
        >
          {n.label}
        </button>
      ))}
    </>
  );
}

/**
 * 狭い画面の下のタブ。キットの CSS は `body > .bottom-tabs` だけを出すので、body 直下へ portal する。
 * 項目が多いときは、残りを「その他」のメニューに畳む (横に scroll させて右の項目を隠さない)。
 * 今の画面が「その他」の中にあるときは、「その他」のタブを「いまここ」として示し、開いた中の項目にも印を付ける。
 */
function BottomTabs({ items, current, navigate }: { items: readonly NavItem[]; current: Screen; navigate: (p: string, o?: NavigateOptions) => void }) {
  if (typeof document === "undefined") return null;
  const { primary, more } = splitBottomTabs(items);
  return createPortal(
    <nav className="bottom-tabs" aria-label="画面の切り替え (下のタブ)">
      <NavButtons items={primary} current={current} navigate={navigate} />
      {more.length > 0 ? (
        <PopMenu
          label="その他"
          ariaLabel={`その他の画面 (${more.map((n) => n.label).join("・")})`}
          placement="above"
          buttonClassName="bottom-tabs-more"
          current={more.some((n) => n.screen === current)}
          items={more.map((n) => ({ key: n.screen, label: n.label, current: n.screen === current, onSelect: () => navigate(n.path) }))}
        />
      ) : null}
    </nav>,
    document.body,
  );
}
