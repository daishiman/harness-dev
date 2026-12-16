// 利用者 (T08 / O4 の「利用者の追加・削除」)。許可リストに載せた人だけがログインと MCP を使える。
//
// 付けてよい人かを判断できるよう、メールアドレスに加えて名前と所属を持つ (値は管理者も本人も入れられる。扱う個人情報の正本は
// docs/personal-data.md)。追加は member として載せるだけで、権限は付かない。使えるプラグインは、行の「N件」から開く
// sheet (人の軸に固定した縦 1 列) で選ぶ。
// 停止と再開、名前と所属の変更は元に戻せるので確認を挟まず、toast に「元に戻す」を置く。
// 行には主な操作 (使えるプラグインを選ぶ・未登録なら名前と所属を登録する) だけを出し、ほかは「その他の操作」に畳む。
// 追加の欄は「利用者を追加」で開く (1 人もいないときは最初から開く)。
// 確認コードの再設定と削除は元に戻せないので、確認の modal を挟む (外側を押しても閉じない)。
// member のログインと MCP の接続は「ログインと MCP の接続」の modal で終わらせる・切る。どちらも本人がログインし直す・
// つなぎ直すと戻るので、確認は挟まない (切っても権限は残る。使えなくするのは権限を外すか、停止する)。
// 本人が出したメールアドレスの変更の申請は、利用者の一覧の上に別の区切りで出す (components/email-requests.tsx。
// 待っている申請が無いときは何も出さない)。承認すると、その人の行のメールアドレスが変わるので、一覧を読み直す。

import { useEffect, useId, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import { api } from "../api.ts";
import type { GrantsView, UserRow, UserStatus } from "../api.ts";
import { formatDate, formatInt, userStatusLabel } from "../format.ts";
import { isEmail, useLateValidation } from "../hooks/ux-patterns.tsx";
import { ConnectionsList, ConnectionsNote } from "../components/connections.tsx";
import { EmailRequests } from "../components/email-requests.tsx";
import { checkProfile, clearFixed, NO_ERRORS, ProfileFields } from "../components/profile.tsx";
import type { ProfileErrors, ProfileValue } from "../components/profile.tsx";
import { personLabel, sortUsers, totpResetAvailability, userActions } from "../logic.ts";
import { asFailure, Badge, BusyButton, EmptyState, Facts, LoadFailed, Loading, Modal, PopMenu, ResponsiveList, SendFailed, useLoad, useToast } from "../ui.tsx";
import type { PopMenuItem } from "../ui.tsx";
import type { ScreenProps } from "../ui.tsx";
import { AccessSheet } from "./AccessSheet.tsx";

const validateEmail = (v: string) =>
  v.trim() === "" ? "メールアドレスを入力してください。" : isEmail(v.trim()) ? null : "「名前@ドメイン」の形で入力してください。";

type Pending = { kind: "reset" | "delete"; user: UserRow } | null;

export function Users({ viewer, refreshSession }: ScreenProps) {
  const { load, reload } = useLoad(api.grants);
  // 使えるプラグインを選ぶ sheet の相手。追加の直後に開くときは、読み直しが届くまで (その人が一覧に現れるまで) 待つ
  const [sheetUser, setSheetUser] = useState<string | null>(null);
  const view = load.state === "ready" ? load.data : null;
  const sheetReady = view !== null && sheetUser !== null && view.users.some((u) => u.id === sheetUser);
  // 追加の欄の開閉。1 人もいないときは、することが追加しかないので開いたままにする
  const [adding, setAdding] = useState(false);
  const empty = view !== null && view.users.length === 0;
  const formOpen = adding || empty;
  const openButton = useRef<HTMLButtonElement | null>(null);
  const returnFocus = useRef(false);
  useEffect(() => {
    if (!formOpen && returnFocus.current) {
      returnFocus.current = false;
      openButton.current?.focus();
    }
  }, [formOpen]);
  return (
    <section data-aidd-screen="users">
      <h1 className="page-title">利用者</h1>
      <p data-aidd-copy="next_action">
        ここに載せた人だけが、ログインと MCP を使えます。追加しただけでは何も使えないので、行の「使えるプラグイン」から選んでください。
      </p>
      {formOpen ? (
        <AddUserForm
          onAdded={reload}
          onPick={setSheetUser}
          autoFocus={adding}
          onClose={
            empty
              ? undefined
              : () => {
                  returnFocus.current = true;
                  setAdding(false);
                }
          }
        />
      ) : (
        <div className="demo-row">
          <button type="button" className="btn btn-primary" ref={openButton} onClick={() => setAdding(true)}>
            利用者を追加
          </button>
        </div>
      )}
      <EmailRequests
        viewerEmail={viewer.email}
        onChanged={(self) => {
          reload();
          // 自分の申請を承認したときは、右上などに出す自分のアドレスも新しくする
          if (self) void refreshSession();
        }}
      />
      {load.state === "loading" ? <Loading /> : null}
      {load.state === "failed" ? <LoadFailed error={load.error} onRetry={reload} /> : null}
      {view !== null ? <UserList view={view} reload={reload} onPick={setSheetUser} /> : null}
      {sheetReady ? (
        <AccessSheet view={view} focus={{ kind: "user", userId: sheetUser }} onClose={() => setSheetUser(null)} onChanged={reload} />
      ) : null}
    </section>
  );
}

// --- 追加 ----------------------------------------------------------------------------------

function AddUserForm({
  onAdded,
  onPick,
  autoFocus,
  onClose,
}: {
  onAdded: () => void;
  onPick: (userId: string) => void;
  /** 「利用者を追加」で開いたときは、メールアドレスの欄へ focus を移す */
  autoFocus: boolean;
  /** 閉じられないとき (1 人もいないとき) は渡さない */
  onClose?: () => void;
}) {
  const id = useId();
  const emailRef = useRef<HTMLInputElement | null>(null);
  useEffect(() => {
    if (autoFocus) emailRef.current?.focus();
  }, [autoFocus]);
  const errId = `${id}-err`;
  const toast = useToast();
  const [email, setEmail] = useState("");
  const [profile, setProfile] = useState<ProfileValue>({ name: "", org: "" });
  const [profileErrors, setProfileErrors] = useState<ProfileErrors>(NO_ERRORS);
  const [busy, setBusy] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const late = useLateValidation(validateEmail);
  const emailError = serverError ?? late.error;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const local = validateEmail(email);
    const pe = checkProfile(profile);
    setServerError(local);
    setProfileErrors(pe);
    if (local !== null || pe.name !== null || pe.org !== null) return;
    setBusy(true);
    try {
      const r = await api.addUser(email.trim(), profile.name.trim(), profile.org.trim());
      setEmail("");
      setProfile({ name: "", org: "" });
      toast.show({
        tone: "success",
        message: `${r.user.name} (${r.user.org}) を追加しました`,
        sub: "まだ何も使えません。使えるプラグインを選んでください。",
        action: { label: "使えるプラグインを選ぶ", run: () => onPick(r.user.id) },
      });
      onAdded();
    } catch (err) {
      const f = asFailure(err);
      setServerError(`${f.message}${f.next}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card card-pad users-add" onSubmit={(e) => void submit(e)} noValidate>
      <h2 className="section-heading">利用者を追加する</h2>
      <div className="field">
        <label htmlFor={id}>メールアドレス</label>
        <input
          id={id}
          ref={emailRef}
          type="email"
          value={email}
          placeholder="name@company.co.jp"
          autoComplete="off"
          inputMode="email"
          aria-invalid={emailError !== null}
          aria-describedby={emailError !== null ? errId : undefined}
          onBlur={late.onBlur}
          onChange={(e) => {
            setEmail(e.target.value);
            setServerError(null);
            late.onChange(e.target.value);
          }}
        />
        {emailError !== null ? (
          <p className="error-msg" id={errId} data-aidd-copy="field_error_with_recovery">
            {emailError}
          </p>
        ) : null}
      </div>
      <ProfileFields
        value={profile}
        errors={profileErrors}
        disabled={busy}
        onChange={(next, key) => {
          setProfile(next);
          // 直った欄の赤だけを消す (入力の途中で新たに赤くはしない)
          setProfileErrors((pe) => clearFixed(pe, next, key));
        }}
      />
      <div className="demo-row">
        <BusyButton type="submit" className="btn btn-primary" busy={busy} busyLabel="追加しています">
          追加する
        </BusyButton>
        {onClose !== undefined ? (
          <button type="button" className="btn btn-tertiary" disabled={busy} onClick={onClose}>
            閉じる
          </button>
        ) : null}
      </div>
    </form>
  );
}

// --- 名前と所属の変更 --------------------------------------------------------------------------

function ProfileModal({ user, onClose, onSaved }: { user: UserRow; onClose: () => void; onSaved: () => void }) {
  const toast = useToast();
  const [value, setValue] = useState<ProfileValue>({ name: user.name ?? "", org: user.org ?? "" });
  const [errors, setErrors] = useState<ProfileErrors>(NO_ERRORS);
  const [busy, setBusy] = useState(false);
  const [sendError, setSendError] = useState<unknown>(null);
  const registered = user.name !== null && user.org !== null;

  const restore = async (name: string, org: string) => {
    try {
      await api.setProfile(user.id, name, org);
      toast.show({ tone: "success", message: "名前と所属を元に戻しました" });
    } catch (e) {
      toast.fail(e);
    } finally {
      onSaved();
    }
  };

  const save = async () => {
    const pe = checkProfile(value);
    setErrors(pe);
    if (pe.name !== null || pe.org !== null) return;
    setBusy(true);
    setSendError(null);
    try {
      const r = await api.setProfile(user.id, value.name.trim(), value.org.trim());
      if (!r.changed) {
        toast.show({ tone: "success", message: "変更はありませんでした", sub: "同じ名前と所属が登録されていました。" });
      } else {
        // 前の値に戻せるのは、前に値があったときだけ (未登録へは戻せない。空の名前は受け付けない)
        const before = registered ? { name: user.name!, org: user.org! } : null;
        toast.show({
          tone: "success",
          message: `${r.name} (${r.org}) で保存しました`,
          sub: "監査ログには、変えたことだけを残します (名前と所属の値は残しません)。",
          action: before === null ? undefined : { label: "元に戻す", run: () => void restore(before.name, before.org) },
        });
      }
      onSaved();
      onClose();
    } catch (e) {
      setSendError(e);
      setBusy(false);
    }
  };

  return (
    <Modal
      title={registered ? "名前と所属を直す" : "名前と所属を登録する"}
      onClose={onClose}
      busy={busy}
      closeOnBackdrop={false}
      foot={
        <>
          <button type="button" className="btn btn-secondary" disabled={busy} onClick={onClose}>
            キャンセル
          </button>
          <BusyButton className="btn btn-primary" busy={busy} busyLabel="保存しています" onClick={() => void save()}>
            保存する
          </BusyButton>
        </>
      }
    >
      <dl className="def-list">
        <dt>メールアドレス</dt>
        <dd>{user.email}</dd>
      </dl>
      <form
        className="profile-form"
        noValidate
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
      >
        <ProfileFields
          value={value}
          errors={errors}
          disabled={busy}
          onChange={(next, key) => {
            setValue(next);
            setErrors((pe) => clearFixed(pe, next, key));
          }}
        />
      </form>
      {sendError === null ? null : <SendFailed error={sendError} />}
    </Modal>
  );
}

// --- ログインと MCP の接続 (member だけ。管理者の分は、本人がアカウントの画面で扱う) ---------------------

function SignInsModal({ user, onClose }: { user: UserRow; onClose: () => void }) {
  const toast = useToast();
  const who = personLabel(user);
  // 開いたときだけ読む (接続の一覧は KV の list を 1 回使う。1 日 1,000 回まで)
  const { load, reload } = useLoad(() => api.userConnections(user.id), [user.id]);
  const [ending, setEnding] = useState(false);

  const endAll = async () => {
    setEnding(true);
    try {
      const r = await api.endUserSessions(user.id);
      toast.show(
        r.ended > 0
          ? { tone: "success", message: `${who} のログインを ${formatInt(r.ended)}件 終わらせました`, sub: "本人は次に開いたときに、ログインし直します。" }
          : { tone: "success", message: "終わらせるログインはありませんでした", sub: "この人は、いまどの端末でもログインしていません。" },
      );
    } catch (e) {
      toast.fail(e);
    } finally {
      setEnding(false);
    }
  };

  return (
    <Modal
      title="ログインと MCP の接続"
      onClose={onClose}
      busy={ending}
      foot={
        <>
          <button type="button" className="btn btn-tertiary" disabled={ending} onClick={onClose}>
            閉じる
          </button>
          <BusyButton className="btn btn-secondary" busy={ending} busyLabel="終わらせています" onClick={() => void endAll()}>
            ログインを全部終わらせる
          </BusyButton>
        </>
      }
    >
      <dl className="def-list">
        <dt>利用者</dt>
        <dd>{who}</dd>
        <dt>メールアドレス</dt>
        <dd>{user.email}</dd>
      </dl>
      <p data-aidd-copy="next_action">
        「ログインを全部終わらせる」は、この人の管理画面のログインを、すべての端末で終わらせます。本人はログインし直せば使えます。MCP の接続は切れないので、切るときは下の一覧から切ってください。
      </p>
      <h3 className="section-heading">MCP の接続</h3>
      <ConnectionsNote audience="admin" />
      {load.state === "loading" ? <Loading /> : null}
      {load.state === "failed" ? <LoadFailed error={load.error} onRetry={reload} /> : null}
      {load.state === "ready" ? (
        <ConnectionsList
          audience="admin"
          list={load.data}
          revoke={(grantId) => api.revokeUserConnection(user.id, grantId)}
          onChanged={reload}
        />
      ) : null}
    </Modal>
  );
}

// --- 一覧 ----------------------------------------------------------------------------------

function UserList({ view, reload, onPick }: { view: GrantsView; reload: () => void; onPick: (userId: string) => void }) {
  const toast = useToast();
  const rows = useMemo(() => sortUsers(view.users), [view.users]);
  const grantCount = useMemo(() => {
    const m = new Map<string, number>();
    for (const g of view.grants) m.set(g.userId, (m.get(g.userId) ?? 0) + 1);
    return m;
  }, [view.grants]);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [pending, setPending] = useState<Pending>(null);
  const [editing, setEditing] = useState<UserRow | null>(null);
  const [signIns, setSignIns] = useState<UserRow | null>(null);
  const [confirmBusy, setConfirmBusy] = useState(false);
  const [confirmError, setConfirmError] = useState<unknown>(null);

  const setStatus = async (u: UserRow, next: UserStatus, withUndo: boolean) => {
    setBusyId(u.id);
    const who = personLabel(u);
    try {
      await api.setStatus(u.id, next);
      const undo = withUndo ? { label: "元に戻す", run: () => void setStatus(u, u.status, false) } : undefined;
      toast.show(
        next === "suspended"
          ? {
              tone: "success",
              message: `${who} を停止しました`,
              sub: "次の MCP の呼び出しから使えなくなります。管理画面のログインも切れます。",
              action: undo,
            }
          : { tone: "success", message: `${who} を再開しました`, sub: "権限のあるプラグインを、また使えます。", action: undo },
      );
    } catch (e) {
      toast.fail(e);
    } finally {
      setBusyId(null);
      reload();
    }
  };

  const runConfirmed = async () => {
    if (pending === null) return;
    setConfirmBusy(true);
    setConfirmError(null);
    try {
      if (pending.kind === "delete") {
        await api.deleteUser(pending.user.id);
        toast.show({
          tone: "success",
          message: `${personLabel(pending.user)} を削除しました`,
          sub: "名前・所属・メールアドレスも消えました。監査ログの記録は、内部の番号だけで残ります。",
        });
      } else {
        const r = await api.resetTotp(pending.user.id);
        toast.show(
          r.reset
            ? { tone: "success", message: "確認コードを再設定しました", sub: "この人は次のログインで、確認コードを登録し直します。" }
            : { tone: "success", message: "再設定するものはありませんでした", sub: "確認コードはまだ登録されていませんでした。" },
        );
      }
      setPending(null);
      reload();
    } catch (e) {
      setConfirmError(e);
    } finally {
      setConfirmBusy(false);
    }
  };

  if (rows.length === 0) {
    return (
      <EmptyState title="利用者はまだいません">
        <p data-aidd-copy="next_action">上の欄にメールアドレス・名前・所属を入れて追加してください。</p>
      </EmptyState>
    );
  }

  const missing = rows.filter((u) => u.name === null || u.org === null).length;

  const openConfirm = (kind: "reset" | "delete", user: UserRow) => {
    setConfirmError(null);
    setPending({ kind, user });
  };

  /** 誰かが分かる 3 つ (名前・所属・メールアドレス) を 2 行で。未登録の行は、何が足りないかを 2 行目に出す。 */
  const who = (u: UserRow) => (
    <>
      <span data-aidd-copy="label">{u.name ?? u.email}</span>
      {u.name === null || u.org === null ? (
        <span className="cell-sub" data-aidd-copy="status">
          {u.name === null ? "名前と所属が未登録です" : "所属が未登録です"}
        </span>
      ) : (
        <span className="cell-sub" data-aidd-copy="value">
          <Facts items={[u.org, u.email]} />
        </span>
      )}
    </>
  );

  const countButton = (u: UserRow) => {
    const n = grantCount.get(u.id) ?? 0;
    return (
      <button
        type="button"
        className="btn btn-secondary grant-count"
        aria-label={`${personLabel(u)} が使えるプラグイン ${formatInt(n)}件。選び直す`}
        onClick={() => onPick(u.id)}
      >
        {formatInt(n)}件
      </button>
    );
  };

  /** 未登録の人の行にだけ出す主な操作 (付けてよい人かを判断する前に、名前と所属を埋める)。 */
  const registerButton = (u: UserRow, label: string) =>
    u.name === null || u.org === null ? (
      <button
        type="button"
        className="btn btn-secondary"
        disabled={busyId === u.id}
        aria-label={`${personLabel(u)} の名前と所属を登録する`}
        onClick={() => setEditing(u)}
      >
        {label}
      </button>
    ) : null;

  /**
   * 行の「その他の操作」。よく使わない操作と、取り消せない操作 (削除は最後に区切って置く) をここに畳む。
   * 管理者の行は停止・削除などを出さず、できない理由を面の先頭に出す。出す項目が無い行はメニューを置かずに理由だけを書く。
   */
  const more = (u: UserRow) => {
    const can = userActions(u);
    const reset = totpResetAvailability(u);
    const items: PopMenuItem[] = [];
    if (u.name !== null && u.org !== null) items.push({ key: "profile", label: "名前と所属を直す", onSelect: () => setEditing(u) });
    if (can.allowed) {
      items.push(
        u.status === "active"
          ? { key: "suspend", label: "停止する", onSelect: () => void setStatus(u, "suspended", true) }
          : { key: "resume", label: "再開する", onSelect: () => void setStatus(u, "active", true) },
      );
      if (reset.allowed) items.push({ key: "reset", label: "確認コードを再設定", onSelect: () => openConfirm("reset", u) });
      items.push({ key: "sign-ins", label: "ログインと MCP の接続", onSelect: () => setSignIns(u) });
      items.push({ key: "delete", label: "削除する", danger: true, onSelect: () => openConfirm("delete", u) });
    }
    if (items.length === 0) {
      return (
        <span className="cell-sub" data-aidd-copy="status">
          {can.reason}
        </span>
      );
    }
    return (
      <PopMenu
        label="その他の操作"
        ariaLabel={`${personLabel(u)} のその他の操作`}
        items={items}
        note={can.allowed ? undefined : (can.reason ?? undefined)}
        disabled={busyId === u.id}
      />
    );
  };

  const status = (u: UserRow) => {
    const s = userStatusLabel(u.status);
    return (
      <span className="cell-badges">
        <Badge tone={s.tone}>{s.text}</Badge>
        {u.role === "admin" ? <Badge tone="tag">管理者</Badge> : null}
      </span>
    );
  };

  const table = () => (
    <table className="table-nowrap users-table" aria-label="利用者の一覧">
      <thead>
        <tr>
          <th scope="col">名前・所属</th>
          <th scope="col">状態</th>
          <th scope="col">使えるプラグイン</th>
          <th scope="col">ログイン</th>
          <th scope="col">確認コード</th>
          <th scope="col">追加日</th>
          <th scope="col" className="cell-actions">
            操作
          </th>
        </tr>
      </thead>
      <tbody>
        {rows.map((u) => (
          <tr key={u.id}>
            <th scope="row" className="cell-wrap user-name-cell">
              {who(u)}
            </th>
            <td>{status(u)}</td>
            <td>{countButton(u)}</td>
            <td>{u.signedIn ? "✓ 済み" : "まだ"}</td>
            <td>{u.totp ? "✓ 登録済み" : "未登録"}</td>
            <td>{formatDate(u.createdAt)}</td>
            <td className="cell-actions">
              <div className="row-actions">
                {registerButton(u, "登録する")}
                {more(u)}
              </div>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );

  const cards = () =>
    rows.map((u) => (
      <div className="deal-card" key={u.id}>
        <div className="dc-main">
          <span className="dc-title" data-aidd-copy="label">
            {personLabel(u)}
          </span>
          <span className="dc-sub" data-aidd-copy="value">
            <Facts
              items={[
                u.name === null ? "名前と所属が未登録" : (u.org ?? "所属が未登録"),
                u.name === null ? null : u.email,
                u.signedIn ? "ログイン済み" : "未ログイン",
                u.totp ? "確認コード登録済み" : "確認コード未登録",
              ]}
            />
          </span>
          <div className="row-actions">
            <button type="button" className="btn btn-secondary" onClick={() => onPick(u.id)}>
              使えるプラグイン {formatInt(grantCount.get(u.id) ?? 0)}件
            </button>
            {registerButton(u, "名前と所属を登録する")}
            {more(u)}
          </div>
        </div>
        <div className="dc-right">{status(u)}</div>
      </div>
    ));

  return (
    <>
      <h2 className="section-heading">
        登録されている人
        <span className="count" data-aidd-copy="value">
          {formatInt(rows.length)}人
        </span>
      </h2>
      {missing > 0 ? (
        <div className="caution-panel">
          <p data-aidd-copy="next_action">
            名前か所属が未登録の人が {formatInt(missing)}人います。付けてよい人かを判断できるよう、先に登録してください。
          </p>
        </div>
      ) : null}
      <div className="card">
        <ResponsiveList table={table} cards={cards} />
      </div>
      {editing === null ? null : <ProfileModal user={editing} onClose={() => setEditing(null)} onSaved={reload} />}
      {signIns === null ? null : <SignInsModal user={signIns} onClose={() => setSignIns(null)} />}
      {pending === null ? null : (
        <Modal
          title={pending.kind === "delete" ? "この利用者を削除しますか" : "確認コードを再設定しますか"}
          onClose={() => setPending(null)}
          closeOnBackdrop={false}
          busy={confirmBusy}
          foot={
            <>
              <button type="button" className="btn btn-tertiary" disabled={confirmBusy} onClick={() => setPending(null)}>
                キャンセル
              </button>
              <BusyButton
                className="btn btn-danger-solid"
                busy={confirmBusy}
                busyLabel={pending.kind === "delete" ? "削除しています" : "再設定しています"}
                onClick={() => void runConfirmed()}
              >
                {pending.kind === "delete" ? "削除する" : "再設定する"}
              </BusyButton>
            </>
          }
        >
          <dl className="def-list">
            <dt>利用者</dt>
            <dd>{personLabel(pending.user)}</dd>
            <dt>所属</dt>
            <dd>{pending.user.org ?? "未登録"}</dd>
            <dt>メールアドレス</dt>
            <dd>{pending.user.email}</dd>
            <dt>権限</dt>
            <dd>
              <span className="num" data-aidd-copy="value">
                {formatInt(grantCount.get(pending.user.id) ?? 0)}
              </span>
              <span className="unit">件</span>
            </dd>
          </dl>
          <div className="caution-panel">
            <p data-aidd-copy="irreversible_warning">
              {pending.kind === "delete"
                ? "許可リストから外れ、付いている権限・名前・所属もすべて消えます。次の MCP の呼び出しから使えなくなり、元に戻せません。監査ログの記録は残ります。"
                : "今の認証アプリの登録は使えなくなり、元に戻せません。この人は次のログインで、確認コードを登録し直します。"}
            </p>
          </div>
          {confirmError === null ? null : <SendFailed error={confirmError} />}
        </Modal>
      )}
    </>
  );
}
