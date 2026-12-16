// 画面の共通部品 (T08)。見た目はすべてキット (aidd catalog-default) の class に任せ、ここでは振る舞いだけを持つ。
//
// キットの判定 (v1) に合わせた約束:
//   - 文字を直接持つ span / p / div には data-aidd-copy を付ける (見出し・label・button・td などは不要)
//   - 表とカードは片方だけを描く (隠れた checkbox も寸法の判定に入るため、CSS で隠すだけにしない)
//   - modal は閉じている間は描かない (隠れた操作要素を残さない)

import { Fragment, createContext, useCallback, useContext, useEffect, useId, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import { ApiFailure } from "./api.ts";
import type { Viewer } from "./api.ts";
import { formatInt, groupHooks } from "./format.ts";
import { formatNumParts } from "./hooks/ux-patterns.tsx";

// --- 画面の共通の props --------------------------------------------------------------------

export interface NavigateOptions {
  /** 履歴を増やさずに今の URL を置き換える (広い画面で一覧の中の選択を変えるときなど) */
  replace?: boolean;
  /** 画面の先頭へ戻さない (同じ画面の中で選択だけを変えるとき) */
  keepScroll?: boolean;
}

export interface ScreenProps {
  viewer: Viewer;
  /** 今の URL の path (`/plugins/<slug>` の slug を画面が読む) */
  path: string;
  /** 画面を移る (既定は history.pushState)。URL は logic.ts の ADMIN_NAV と同じ */
  navigate: (path: string, opts?: NavigateOptions) => void;
  /** session を読み直す (確認コードを登録し直したあと、viewer の twoFactorEnabled を新しくする) */
  refreshSession: () => Promise<void>;
}

// --- 数 ------------------------------------------------------------------------------------

/** 数を桁区切り付きで出す (カンマは .num-sep で小さくする)。 */
export function Num({ value }: { value: number | null }) {
  return (
    <span className="num" data-aidd-copy="value">
      {formatNumParts(value)}
    </span>
  );
}

// --- 状態の badge --------------------------------------------------------------------------

export type Tone = "success" | "warning" | "danger" | "active" | "tag" | "closed";

/**
 * 記号と文言の組で出す (色だけに頼らない)。class はキットの語彙をそのまま並べる。
 *   success 済み・有効 / warning 注意 / danger 拒否 / active 進行中・情報 / tag 区分の名札 / closed 止めたもの (打消し線)
 */
export function Badge({ tone, children }: { tone: Tone; children: ReactNode }) {
  switch (tone) {
    case "success":
      return (
        <span className="badge badge-success" data-aidd-copy="status">
          {children}
        </span>
      );
    case "warning":
      return (
        <span className="badge badge-warning" data-aidd-copy="status">
          {children}
        </span>
      );
    case "danger":
      return (
        <span className="badge badge-danger" data-aidd-copy="status">
          {children}
        </span>
      );
    case "active":
      return (
        <span className="badge badge-active" data-aidd-copy="status">
          {children}
        </span>
      );
    case "closed":
      return (
        <span className="badge badge-closed" data-aidd-copy="status">
          {children}
        </span>
      );
    default:
      return (
        <span className="badge badge-tag" data-aidd-copy="status">
          {children}
        </span>
      );
  }
}

// --- toast ---------------------------------------------------------------------------------

export interface ToastInput {
  tone: "success" | "error";
  message: string;
  /** 2 行目 (誤りなら「次にすること」) */
  sub?: string | undefined;
  /** 「元に戻す」など。押すと toast を閉じてから run を呼ぶ */
  action?: { label: string; run: () => void } | undefined;
}

interface ToastItem extends ToastInput {
  id: number;
}

interface ToastApi {
  show: (t: ToastInput) => void;
  /** ApiFailure を「何が起きたか + 次にすること」の toast にする */
  fail: (e: unknown) => void;
}

const ToastContext = createContext<ToastApi | null>(null);

/** 成功は約 6 秒で消える。誤りは手で閉じるまで残す (読み終える前に消さない)。 */
const SUCCESS_MS = 6000;

export function asFailure(e: unknown): ApiFailure {
  if (e instanceof ApiFailure) return e;
  return new ApiFailure(0, "client", "画面の処理で問題が起きました。", "画面を読み込み直してから、もう一度操作してください。");
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const seq = useRef(0);
  const timers = useRef(new Map<number, ReturnType<typeof setTimeout>>());

  const dismiss = useCallback((id: number) => {
    const t = timers.current.get(id);
    if (t !== undefined) clearTimeout(t);
    timers.current.delete(id);
    setItems((prev) => prev.filter((x) => x.id !== id));
  }, []);

  const show = useCallback(
    (t: ToastInput) => {
      seq.current += 1;
      const id = seq.current;
      setItems((prev) => [...prev.slice(-2), { ...t, id }]);
      if (t.tone === "success") timers.current.set(id, setTimeout(() => dismiss(id), SUCCESS_MS));
    },
    [dismiss],
  );

  const fail = useCallback(
    (e: unknown) => {
      const f = asFailure(e);
      show({ tone: "error", message: f.message, sub: f.next });
    },
    [show],
  );

  useEffect(() => {
    const map = timers.current;
    return () => {
      for (const t of map.values()) clearTimeout(t);
    };
  }, []);

  const value = useMemo(() => ({ show, fail }), [show, fail]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-region" aria-live="polite">
        {items.map((t) =>
          t.tone === "success" ? (
            <div key={t.id} className="toast toast-success" role="status">
              <div className="toast-msg">
                {t.message}
                {t.sub === undefined ? null : <div className="t-sub">{t.sub}</div>}
              </div>
              {t.action === undefined ? null : (
                <button
                  type="button"
                  className="toast-action"
                  onClick={() => {
                    dismiss(t.id);
                    t.action?.run();
                  }}
                >
                  {t.action.label}
                </button>
              )}
            </div>
          ) : (
            <div key={t.id} className="toast toast-error" role="alert">
              <div className="toast-msg">
                {t.message}
                {t.sub === undefined ? null : <div className="t-sub">{t.sub}</div>}
              </div>
              <button type="button" className="toast-action" onClick={() => dismiss(t.id)}>
                閉じる
              </button>
            </div>
          ),
        )}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastApi {
  const ctx = useContext(ToastContext);
  if (ctx === null) throw new Error("ToastProvider の外で useToast を呼んだ");
  return ctx;
}

// --- modal ---------------------------------------------------------------------------------

const FOCUSABLE = 'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

export interface ModalProps {
  title: string;
  onClose: () => void;
  children: ReactNode;
  /** 下端のボタン (右寄せ。主ボタンを最後に置く) */
  foot: ReactNode;
  /** 破壊的な確認は外側を押しても閉じない (誤って閉じて、何も起きなかったと思わせない) */
  closeOnBackdrop?: boolean;
  /** 送信中は ESC でも閉じない */
  busy?: boolean;
  /**
   * 幅や中の並びを変えるときの種類 (data-variant に出し、index.css が [data-variant] で受ける)。
   * class に足さないのは、キットの照合 (catalog-default verify) が class を文字どおりの値でしか読めないため。
   */
  variant?: "access-sheet";
}

/** 開いている間だけ描く。開いたら最初の操作要素へ focus、閉じたら元の要素へ戻す。Tab は modal の中を回る。 */
export function Modal({ title, onClose, children, foot, closeOnBackdrop = true, busy = false, variant }: ModalProps) {
  const titleId = useId();
  const ref = useRef<HTMLDivElement | null>(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  const busyRef = useRef(busy);
  busyRef.current = busy;

  useEffect(() => {
    const before = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const first = ref.current?.querySelector<HTMLElement>(FOCUSABLE);
    first?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !busyRef.current) {
        e.preventDefault();
        closeRef.current();
        return;
      }
      if (e.key !== "Tab" || ref.current === null) return;
      const list = [...ref.current.querySelectorAll<HTMLElement>(FOCUSABLE)];
      const head = list[0];
      const tail = list[list.length - 1];
      if (head === undefined || tail === undefined) return;
      if (e.shiftKey && document.activeElement === head) {
        e.preventDefault();
        tail.focus();
      } else if (!e.shiftKey && document.activeElement === tail) {
        e.preventDefault();
        head.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      before?.focus();
    };
  }, []);

  return (
    <div
      className="modal-overlay"
      onMouseDown={(e) => {
        if (closeOnBackdrop && !busy && e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className="modal"
        data-variant={variant}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        ref={ref}
      >
        <div className="modal-head">
          <h2 className="modal-title" id={titleId}>
            {title}
          </h2>
        </div>
        <div className="modal-body">{children}</div>
        <div className="modal-foot">{foot}</div>
      </div>
    </div>
  );
}

// --- 写す欄 --------------------------------------------------------------------------------

/**
 * フックの登録 (いつ = event・何に = matcher) の一覧。同じ組はまとめて数える。
 * matcher は「Bash|Write|…」のように長いので、語の途中ではなく | の後ろで折り返せるようにする。
 */
export function HookList({ hooks }: { hooks: readonly { event: string; matcher: string }[] }) {
  return (
    <ul className="spec-list">
      {groupHooks(hooks).map((k) => (
        <li key={`${k.event}:${k.matcher}`} data-aidd-copy="value">
          <code data-aidd-copy="value">{k.event}</code>
          {k.matcher === "" ? null : (
            <>
              {" "}
              (
              <code data-aidd-copy="value">
                {k.matcher.split("|").map((part, i) => (
                  <Fragment key={i}>
                    {i === 0 ? null : (
                      <>
                        |<wbr />
                      </>
                    )}
                    {part}
                  </Fragment>
                ))}
              </code>
              )
            </>
          )}
          {k.count === 1 ? null : `・${formatInt(k.count)}件`}
        </li>
      ))}
    </ul>
  );
}

/**
 * 短い項目を「・」でつなぐ (カードの補足など)。1 項目は 1 つの塊にして語の途中では折らず、区切りの後ろでだけ折り返す。
 * 区切りは前の項目の末尾に付け、行頭に「・」が来ないようにする。null / 空文字の項目は飛ばす。
 */
export function Facts({ items }: { items: readonly (string | null)[] }) {
  const shown = items.filter((t): t is string => t !== null && t !== "");
  return (
    <>
      {shown.map((t, i) => (
        <span className="fact" key={`${i}:${t}`} data-aidd-copy="value">
          {i < shown.length - 1 ? `${t}・` : t}
        </span>
      ))}
    </>
  );
}

export function CopyField({
  label,
  value,
  multiline = false,
  hint,
}: {
  label: string;
  value: string;
  multiline?: boolean;
  /** ラベルの下に出す補足 (置き場所など)。欄の説明として読み上げる */
  hint?: string;
}) {
  const id = useId();
  const hintId = `${id}-hint`;
  const toast = useToast();
  const ref = useRef<HTMLInputElement & HTMLTextAreaElement>(null);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      toast.show({ tone: "success", message: `${label}をコピーしました` });
    } catch {
      ref.current?.select();
      toast.show({ tone: "error", message: "コピーできませんでした。", sub: "欄の中が選ばれているので、手でコピーしてください。" });
    }
  };
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {hint === undefined ? null : (
        <p className="field-hint" id={hintId} data-aidd-copy="next_action">
          {hint}
        </p>
      )}
      {multiline ? (
        <textarea
          id={id}
          ref={ref}
          readOnly
          value={value}
          rows={Math.min(8, value.split("\n").length + 1)}
          spellCheck={false}
          aria-describedby={hint === undefined ? undefined : hintId}
          // textarea は値を子の文字として持つので、文言の分類 (写す値) を付ける。input の値は文字の節にならないので要らない
          data-aidd-copy="value"
        />
      ) : (
        <input
          id={id}
          ref={ref}
          type="text"
          readOnly
          value={value}
          spellCheck={false}
          aria-describedby={hint === undefined ? undefined : hintId}
        />
      )}
      <div className="demo-row">
        <button type="button" className="btn btn-secondary" onClick={() => void copy()}>
          コピーする
        </button>
      </div>
    </div>
  );
}

/**
 * 欄を持たない写すボタン (頼み方の例など、文そのものを画面に出しているとき)。
 * describedBy に文の id を渡すと、読み上げで「何を写すボタンか」が分かる (見える文字は同じ「コピーする」)。
 */
export function CopyButton({ value, what, describedBy }: { value: string; what: string; describedBy?: string }) {
  const toast = useToast();
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      toast.show({ tone: "success", message: `${what}をコピーしました` });
    } catch {
      toast.show({ tone: "error", message: "コピーできませんでした。", sub: "文を選んで、手でコピーしてください。" });
    }
  };
  return (
    <button type="button" className="btn btn-secondary" aria-describedby={describedBy} onClick={() => void copy()}>
      コピーする
    </button>
  );
}

// --- その他の操作 (開閉するメニュー) ----------------------------------------------------------

export interface PopMenuItem {
  key: string;
  label: string;
  onSelect: () => void;
  /** 取り消せない操作 (削除など)。区切りの後ろに、注意の色で出す */
  danger?: boolean;
  disabled?: boolean;
  /** 今の画面を指す項目 (下のタブの「その他」で使う) */
  current?: boolean;
}

/** 開いた面を、開閉のボタンの下 (above なら上) に、ボタンの右端へ揃えて置く。画面からはみ出すときは反対側へ回す。 */
function placePopMenu(panel: HTMLElement, button: HTMLElement, placement: "below" | "above", measured: boolean) {
  const gap = 4;
  const edge = 8;
  const r = button.getBoundingClientRect();
  const s = panel.style;
  s.right = `${Math.max(edge, innerWidth - r.right)}px`;
  s.left = "auto";
  let side = placement;
  if (measured) {
    const h = panel.offsetHeight;
    if (side === "below" && r.bottom + gap + h > innerHeight - edge && r.top - gap - h >= edge) side = "above";
    else if (side === "above" && r.top - gap - h < edge && r.bottom + gap + h <= innerHeight - edge) side = "below";
    const w = panel.offsetWidth;
    if (innerWidth - Math.max(edge, innerWidth - r.right) - w < edge) s.right = `${Math.max(edge, innerWidth - edge - w)}px`;
  }
  if (side === "below") {
    s.top = `${r.bottom + gap}px`;
    s.bottom = "auto";
  } else {
    s.bottom = `${innerHeight - r.top + gap}px`;
    s.top = "auto";
  }
}

/**
 * 行の「その他の操作」や下のタブの「その他」のように、よく使わない操作をまとめて畳むメニュー。
 * HTML の popover を使う: ボタンで開閉し、ESC と外側を押すと閉じ、閉じると focus はボタンへ戻る (ブラウザの仕組み)。
 * 項目は矢印キーで動く menu ではなく button の並びにする (Tab で進む。アカウントのメニューと同じ)。
 * 閉じている間の面は display: none なので、読み上げにも Tab の順にも入らない。
 */
export function PopMenu({
  label,
  ariaLabel,
  items,
  note,
  placement = "below",
  buttonClassName = "btn btn-tertiary",
  current = false,
  disabled = false,
}: {
  label: string;
  ariaLabel?: string;
  items: readonly PopMenuItem[];
  /** 面の先頭に出す短い文 (できない理由など) */
  note?: string;
  placement?: "below" | "above";
  buttonClassName?: string;
  /** 今の画面が、このメニューの中の項目にあるか (下のタブの「その他」) */
  current?: boolean;
  disabled?: boolean;
}) {
  const panelId = `${useId()}-menu`;
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement | null>(null);
  const panel = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const p = panel.current;
    const b = button.current;
    if (p === null || b === null) return;
    const place = () => placePopMenu(p, b, placement, true);
    // beforetoggle は開く前に同期で来るので、ここで置けば違う場所に一瞬出ることがない (面の大きさはまだ測れない)
    const onBefore = (e: Event) => {
      if ((e as ToggleEvent).newState === "open") placePopMenu(p, b, placement, false);
    };
    const onToggle = (e: Event) => {
      const isOpen = (e as ToggleEvent).newState === "open";
      setOpen(isOpen);
      if (isOpen) {
        place();
        addEventListener("scroll", place, { capture: true, passive: true });
        addEventListener("resize", place);
      } else {
        removeEventListener("scroll", place, { capture: true });
        removeEventListener("resize", place);
      }
    };
    p.addEventListener("beforetoggle", onBefore);
    p.addEventListener("toggle", onToggle);
    return () => {
      p.removeEventListener("beforetoggle", onBefore);
      p.removeEventListener("toggle", onToggle);
      removeEventListener("scroll", place, { capture: true });
      removeEventListener("resize", place);
    };
  }, [placement]);

  const select = (item: PopMenuItem) => {
    panel.current?.hidePopover();
    // Safari は押したボタンに focus を移さないので、閉じたあと明示的にボタンへ戻す (確認の modal が戻り先として覚える)
    button.current?.focus();
    item.onSelect();
  };

  const safe = items.filter((i) => i.danger !== true);
  const danger = items.filter((i) => i.danger === true);
  const item = (i: PopMenuItem) => (
    <button
      key={i.key}
      type="button"
      className="pop-menu-item"
      data-tone={i.danger === true ? "danger" : undefined}
      aria-current={i.current === true ? "page" : undefined}
      disabled={i.disabled}
      onClick={() => select(i)}
    >
      {i.label}
    </button>
  );

  return (
    <>
      <button
        type="button"
        ref={button}
        className={buttonClassName}
        popoverTarget={panelId}
        aria-label={ariaLabel}
        aria-expanded={open}
        aria-current={current ? "page" : undefined}
        disabled={disabled}
      >
        {label}
      </button>
      <div id={panelId} ref={panel} popover="auto" className="pop-menu">
        {note !== undefined ? (
          <p className="pop-menu-note" data-aidd-copy="status">
            {note}
          </p>
        ) : null}
        {safe.map(item)}
        {danger.map(item)}
      </div>
    </>
  );
}

// --- 空の状態 ------------------------------------------------------------------------------

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty-state">
      <p className="es-title">{title}</p>
      {children}
    </div>
  );
}

/** 読み込み中。spinner は動きの代わりの目印で、文言を必ず添える。 */
export function Loading({ label = "読み込んでいます" }: { label?: string }) {
  return (
    <div className="demo-row" role="status">
      <span className="spinner" aria-hidden="true" />
      {label}
    </div>
  );
}

/**
 * 送る・消すなど、終わるまで待つ操作のボタン。待っている間は spinner と busyLabel を出し、もう一度は押せない。
 * 止めるのは disabled でなく aria-disabled: disabled にすると押したボタンから focus が外れて body に落ち
 * (Modal の中なら Modal の外へ出る)、誤りが toast で返ったときに、どこから続けるかを見失う。
 * onClick で既定の動きも止めるので、type="submit" のときに欄で Enter を押しても二重には送らない。
 * disabled は、待っていないのに押せないとき (ほかのボタンが待っている・送るものが無い) に使う。待っている間は busy が勝つ。
 */
export function BusyButton({
  busy,
  busyLabel,
  disabled = false,
  type = "button",
  className,
  onClick,
  children,
  "aria-label": ariaLabel,
}: {
  busy: boolean;
  busyLabel: ReactNode;
  disabled?: boolean;
  type?: "button" | "submit";
  className: string;
  onClick?: () => void;
  children: ReactNode;
  "aria-label"?: string;
}) {
  return (
    <button
      type={type}
      className={className}
      disabled={disabled && !busy}
      aria-disabled={busy || undefined}
      aria-label={ariaLabel}
      onClick={(e) => {
        if (busy) e.preventDefault();
        else onClick?.();
      }}
    >
      {busy ? (
        <>
          <span className="spinner" aria-hidden="true" />
          {busyLabel}
        </>
      ) : (
        children
      )}
    </button>
  );
}

/** 読み込みの失敗。再試行を置く。 */
export function LoadFailed({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const f = asFailure(error);
  return (
    <div className="caution-panel" data-tone="danger" role="alert">
      <p data-aidd-copy="field_error_with_recovery">
        {f.message}
        {f.next}
      </p>
      <div className="demo-row">
        <button type="button" className="btn btn-secondary" onClick={onRetry}>
          もう一度読み込む
        </button>
      </div>
    </div>
  );
}

/**
 * 送ったときの失敗 (読み込みの失敗は LoadFailed)。欄の下や Modal の中に置き、出たときに枠へ移る:
 * 送っている間は送るボタンを止めるので、押したボタンから focus が外れて body に落ちる。
 * 枠へ移せば、読み上げでもキーボードでも、誤りを読んだところから続けられる。
 * note は、失敗の後に何が残っているかなど、その画面だけの 1 文 (次にすることの後ろに続ける)。
 */
export function SendFailed({ error, note }: { error: unknown; note?: string }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => box.current?.focus(), [error]);
  const f = asFailure(error);
  return (
    <div className="caution-panel" data-tone="danger" role="alert" tabIndex={-1} ref={box}>
      <p data-aidd-copy="field_error_with_recovery">
        {f.message}
        {f.next}
        {note}
      </p>
    </div>
  );
}

// --- 表とカードの切り替え ------------------------------------------------------------------

/** キットの container query (@container (max-width: 639px)) と同じ境界 */
export const NARROW_MAX = 639;

/**
 * list-host の幅を測り、表かカードの片方だけを描く。
 * 最初 (SSR と ResizeObserver の前) は表を描く。CSS も同じ境界で .table-scroll / .deal-cards を出し分ける。
 */
export function ResponsiveList({ table, cards }: { table: () => ReactNode; cards: () => ReactNode }) {
  const ref = useRef<HTMLDivElement | null>(null);
  const [narrow, setNarrow] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (el === null || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width;
      if (w !== undefined) setNarrow(w <= NARROW_MAX);
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return (
    <div className="list-host" ref={ref}>
      {narrow ? <div className="deal-cards">{cards()}</div> : <div className="table-scroll">{table()}</div>}
    </div>
  );
}

// --- 読み込み ------------------------------------------------------------------------------

export type Load<T> = { state: "loading" } | { state: "ready"; data: T } | { state: "failed"; error: unknown };

/** API から読む。reload で読み直す (操作の後は、画面で値を作らずに読み直す)。 */
export function useLoad<T>(fetcher: () => Promise<T>, deps: readonly unknown[] = []) {
  const [load, setLoad] = useState<Load<T>>({ state: "loading" });
  const [tick, setTick] = useState(0);
  const fetchRef = useRef(fetcher);
  fetchRef.current = fetcher;
  useEffect(() => {
    let alive = true;
    fetchRef.current().then(
      (data) => {
        if (alive) setLoad({ state: "ready", data });
      },
      (error: unknown) => {
        if (alive) setLoad({ state: "failed", error });
      },
    );
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tick, ...deps]);
  const reload = useCallback(() => setTick((n) => n + 1), []);
  return { load, reload };
}
