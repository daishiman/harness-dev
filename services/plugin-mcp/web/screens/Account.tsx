// アカウントの設定 (本人。利用者と管理者が同じ画面を使う)。
//
// できること: 自分の情報 (メールアドレス・名前・所属・役割・ログインの方法) を見る・名前と所属を直す
// (管理者が直すときと同じ欄と検査。監査ログには直したことだけを残す)・メールアドレスの変更を申請する・取り下げる
// (変わるのは、管理者が利用者の画面で承認したとき。components/email-change.tsx)・パスワードを変える
// (パスワードでログインする人だけ)・ほかの端末のログインを終わらせる・確認コードを登録し直す・MCP の接続を切る。
// できないこと: メールアドレスを自分だけで変える (許可リストの鍵なので、管理者の承認が要る)・役割を変える・
// Google でログインする人のパスワードを決める (Google のアカウントの画面で扱う)・アカウントの削除。ここには置かない。
// 出す項目は docs/personal-data.md の 1・1b・2・2a で決めたものだけで、IP アドレスやブラウザの名前は出さない。
// 一覧は、この画面を開いたときだけ読む (MCP の接続の一覧は KV の list を使い、1 日 1,000 回まで)。
// 題は logic.ts の ACCOUNT_NAV の名前 (ナビ・メニューと同じ)。節の見出しと、題の下の目次は logic.ts の ACCOUNT_SECTIONS から出す。

import { useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { api } from "../api.ts";
import type { AccountSession, MyProfile, Viewer } from "../api.ts";
import { ConnectionsList, ConnectionsNote } from "../components/connections.tsx";
import { EmailChange } from "../components/email-change.tsx";
import { ChangePasswordForm, GooglePasswordNote } from "../components/password.tsx";
import { checkProfile, clearFixed, NO_ERRORS, ProfileFields } from "../components/profile.tsx";
import type { ProfileErrors, ProfileValue } from "../components/profile.tsx";
import { EnrollTotp } from "../components/totp.tsx";
import { formatDateTime, formatInt } from "../format.ts";
import { ACCOUNT_NAV, ACCOUNT_SECTIONS, loginLabel } from "../logic.ts";
import type { PageSection } from "../logic.ts";
import { Badge, BusyButton, LoadFailed, Loading, NARROW_MAX, ResponsiveList, SendFailed, useLoad, useToast } from "../ui.tsx";
import type { Load, ScreenProps } from "../ui.tsx";

export function Account({ viewer, refreshSession }: ScreenProps) {
  const profile = useLoad(api.myProfile);
  const sessions = useLoad(api.mySessions);
  const connections = useLoad(api.myConnections);
  return (
    <section data-aidd-screen="account">
      <h1 className="page-title">{ACCOUNT_NAV.label}</h1>
      <p data-aidd-copy="next_action">
        自分の情報を確かめ、名前と所属を直せます。メールアドレスは変更を申請し、管理者が承認すると変わります。パスワード・ログインしている端末・確認コード・MCP の接続も、ここで自分で整理できます。
      </p>
      <SectionToc sections={Object.values(ACCOUNT_SECTIONS)} />

      <SectionHeading section={ACCOUNT_SECTIONS.profile} />
      <ProfilePanel viewer={viewer} profile={profile.load} onRetry={profile.reload} />

      <SectionHeading section={ACCOUNT_SECTIONS.email} />
      <p data-aidd-copy="next_action">
        メールアドレスは、ログインと利用の許可に使います。そのため自分だけでは変えられず、申請して管理者に承認してもらいます。承認されるまでは、今のアドレスのままです。
      </p>
      <div className="card card-pad account-email">
        <EmailChange
          current={profile.load.state === "ready" ? profile.load.data.email : viewer.email}
          logins={profile.load.state === "ready" ? profile.load.data.logins : null}
          onSettled={() => {
            // 管理者が承認した後なら、今のアドレスが変わっている
            profile.reload();
            void refreshSession();
          }}
        />
      </div>

      <SectionHeading section={ACCOUNT_SECTIONS.password} />
      <div className="card card-pad account-password">
        {viewer.hasPassword ? <ChangePasswordForm onChanged={sessions.reload} /> : <GooglePasswordNote />}
      </div>

      <SectionHeading section={ACCOUNT_SECTIONS.sessions}>
        {sessions.load.state === "ready" ? (
          <span className="count" data-aidd-copy="value">
            {formatInt(sessions.load.data.sessions.length)}件
          </span>
        ) : null}
      </SectionHeading>
      <p data-aidd-copy="next_action">
        端末の名前や場所は記録していないので、ログインした日時で見分けてください。覚えのないログインや、手放した端末のログインは、ここで終わらせます。期限は使うたびに延びます。
      </p>
      {sessions.load.state === "loading" ? <Loading /> : null}
      {sessions.load.state === "failed" ? <LoadFailed error={sessions.load.error} onRetry={sessions.reload} /> : null}
      {sessions.load.state === "ready" ? <SessionList sessions={sessions.load.data.sessions} onChanged={sessions.reload} /> : null}

      <SectionHeading section={ACCOUNT_SECTIONS.totp} />
      <TotpPanel
        viewer={viewer}
        onDone={async () => {
          await refreshSession();
          // 登録し直すと Better Auth が session を作り直すので、いまの端末の行も変わる
          sessions.reload();
        }}
      />

      <SectionHeading section={ACCOUNT_SECTIONS.connections}>
        {connections.load.state === "ready" ? (
          <span className="count" data-aidd-copy="value">
            {formatInt(connections.load.data.connections.length)}件
          </span>
        ) : null}
      </SectionHeading>
      <ConnectionsNote audience="self" />
      {connections.load.state === "loading" ? <Loading /> : null}
      {connections.load.state === "failed" ? (
        <LoadFailed error={connections.load.error} onRetry={connections.reload} />
      ) : null}
      {connections.load.state === "ready" ? (
        <ConnectionsList
          audience="self"
          list={connections.load.data}
          revoke={api.revokeMyConnection}
          onChanged={connections.reload}
        />
      ) : null}
    </section>
  );
}

// --- 目次と節の見出し ------------------------------------------------------------------------

/** 節の見出し。名前と id は section から出す (目次の link と同じもの)。children は名前の後ろに置く件数など。 */
function SectionHeading({ section, children }: { section: PageSection; children?: ReactNode }) {
  return (
    <h2 className="section-heading" id={section.id}>
      {section.title}
      {children}
    </h2>
  );
}

/**
 * 題の下の目次。節の見出しへ飛ぶ。広い画面では開いて置き、狭い画面では閉じて置く (開けば同じ link が出る)。
 * 開け閉めは、置いた後は使う人が決める (幅が変わっても勝手に開け閉めしない)。
 */
function SectionToc({ sections }: { sections: readonly PageSection[] }) {
  const [open, setOpen] = useState(() => typeof matchMedia === "undefined" || !matchMedia(`(max-width: ${NARROW_MAX}px)`).matches);
  return (
    <nav className="page-toc" aria-label="この画面の目次">
      <details className="disclosure" open={open} onToggle={(e) => setOpen(e.currentTarget.open)}>
        <summary>この画面の目次</summary>
        <div className="disclosure-body">
          <ol className="page-toc-list">
            {sections.map((s) => (
              <li key={s.id}>
                <a href={`#${s.id}`} data-aidd-copy="label">
                  {s.title}
                </a>
              </li>
            ))}
          </ol>
        </div>
      </details>
    </nav>
  );
}

// --- あなたの情報 ----------------------------------------------------------------------------

/**
 * メールアドレスと役割は session (viewer) から先に出し、名前・所属・ログインの方法は /api/me/profile を待つ。
 * 名前と所属は本人も管理者も入れられる。入っていなければ「未登録」で、「登録する」から入れる。
 */
function ProfilePanel({
  viewer,
  profile,
  onRetry,
}: {
  viewer: Viewer;
  profile: Load<MyProfile>;
  onRetry: () => void;
}) {
  const p = profile.state === "ready" ? profile.data : null;
  const text = (v: string | null) => (v === null ? "未登録" : v);
  const [editing, setEditing] = useState(false);
  const editButton = useRef<HTMLButtonElement | null>(null);
  const registered = p !== null && p.name !== null && p.org !== null;
  const close = () => {
    setEditing(false);
    // 閉じたら、開いたボタンへ戻る (キーボードで続きを操作できるように)
    requestAnimationFrame(() => editButton.current?.focus());
  };
  return (
    <div className="card card-pad account-profile">
      <dl className="def-list account-who">
        <dt>メールアドレス</dt>
        <dd data-aidd-copy="value">{viewer.email}</dd>
        <dt>名前</dt>
        <dd data-aidd-copy="value">{p === null ? "…" : text(p.name)}</dd>
        <dt>所属</dt>
        <dd data-aidd-copy="value">{p === null ? "…" : text(p.org)}</dd>
        <dt>役割</dt>
        <dd data-aidd-copy="value">{viewer.role === "admin" ? "管理者" : "利用者"}</dd>
        <dt>ログインの方法</dt>
        <dd data-aidd-copy="value">{p === null ? "…" : p.logins.length === 0 ? "記録がありません" : p.logins.map(loginLabel).join("、")}</dd>
      </dl>
      {profile.state === "loading" ? <Loading /> : null}
      {profile.state === "failed" ? <LoadFailed error={profile.error} onRetry={onRetry} /> : null}
      {editing && p !== null ? (
        <ProfileForm profile={p} onClose={close} onSaved={onRetry} />
      ) : (
        <>
          <p className="field-hint" data-aidd-copy="next_action">
            {p !== null && !registered
              ? "名前か所属が未登録です。管理者がプラグインを付けてよい人かを判断できるよう、登録してください。"
              : "名前と所属は、自分で直せます。メールアドレスは、下の「メールアドレスの変更」から申請します。"}
          </p>
          {p === null ? null : (
            <div className="demo-row">
              <button type="button" className="btn btn-secondary" ref={editButton} onClick={() => setEditing(true)}>
                {registered ? "名前と所属を直す" : "名前と所属を登録する"}
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

/**
 * 名前と所属を直す欄 (本人)。欄・検査は管理者の「名前と所属を直す」と同じ (components/profile.tsx)。
 * 直したら toast に「元に戻す」を置く (前に値があったときだけ。未登録へは戻せない)。
 */
function ProfileForm({ profile, onClose, onSaved }: { profile: MyProfile; onClose: () => void; onSaved: () => void }) {
  const toast = useToast();
  const [value, setValue] = useState<ProfileValue>({ name: profile.name ?? "", org: profile.org ?? "" });
  const [errors, setErrors] = useState<ProfileErrors>(NO_ERRORS);
  const [busy, setBusy] = useState(false);
  const [sendError, setSendError] = useState<unknown>(null);
  const before = profile.name !== null && profile.org !== null ? { name: profile.name, org: profile.org } : null;
  const form = useRef<HTMLFormElement | null>(null);
  // 開いたら、名前の欄へ移る
  useEffect(() => form.current?.querySelector("input")?.focus(), []);

  const restore = async (name: string, org: string) => {
    try {
      await api.setMyProfile(name, org);
      toast.show({ tone: "success", message: "名前と所属を元に戻しました" });
    } catch (e) {
      toast.fail(e);
    } finally {
      onSaved();
    }
  };

  const save = async (e: FormEvent) => {
    e.preventDefault();
    const pe = checkProfile(value);
    setErrors(pe);
    if (pe.name !== null || pe.org !== null) return;
    setBusy(true);
    setSendError(null);
    try {
      const r = await api.setMyProfile(value.name.trim(), value.org.trim());
      toast.show(
        r.changed
          ? {
              tone: "success",
              message: `${r.name} (${r.org}) で保存しました`,
              sub: "監査ログには、直したことだけを残します (名前と所属の値は残しません)。",
              action: before === null ? undefined : { label: "元に戻す", run: () => void restore(before.name, before.org) },
            }
          : { tone: "success", message: "変更はありませんでした", sub: "同じ名前と所属が登録されていました。" },
      );
      onSaved();
      onClose();
    } catch (err) {
      setSendError(err);
      setBusy(false);
    }
  };

  return (
    <form className="account-profile-form" ref={form} noValidate onSubmit={(e) => void save(e)}>
      <ProfileFields
        value={value}
        errors={errors}
        disabled={busy}
        onChange={(next, key) => {
          setValue(next);
          setErrors((pe) => clearFixed(pe, next, key));
        }}
      />
      {sendError === null ? null : <SendFailed error={sendError} />}
      <div className="demo-row">
        <BusyButton type="submit" className="btn btn-primary" busy={busy} busyLabel="保存しています">
          保存する
        </BusyButton>
        <button type="button" className="btn btn-secondary" disabled={busy} onClick={onClose}>
          キャンセル
        </button>
      </div>
    </form>
  );
}

// --- ログイン -------------------------------------------------------------------------------

/**
 * ほかの端末のログインは、押すとすぐ終わらせる (その端末でログインし直せば戻るので、確認は挟まない)。
 * いまの端末のログインはここでは終わらせない (API も 409 で断る)。ログアウトを使う。
 */
function SessionList({ sessions, onChanged }: { sessions: AccountSession[]; onChanged: () => void }) {
  const toast = useToast();
  const [busyId, setBusyId] = useState<string | null>(null);

  const end = async (s: AccountSession) => {
    setBusyId(s.id);
    try {
      await api.revokeMySession(s.id);
      toast.show({
        tone: "success",
        message: "ほかの端末のログインを終わらせました",
        sub: "その端末では、次に開いたときにログインし直します。",
      });
    } catch (e) {
      toast.fail(e);
    } finally {
      setBusyId(null);
      onChanged();
    }
  };

  const action = (s: AccountSession) =>
    s.current ? (
      <span className="cell-sub" data-aidd-copy="next_action">
        終わらせるときは、右上のメニューからログアウトしてください。
      </span>
    ) : (
      <BusyButton
        className="btn btn-secondary"
        busy={busyId === s.id}
        busyLabel="終わらせています"
        disabled={busyId !== null}
        aria-label={`${formatDateTime(s.createdAt)}にログインした端末のログインを終わらせる`}
        onClick={() => void end(s)}
      >
        終わらせる
      </BusyButton>
    );

  const table = () => (
    <table className="table-nowrap" aria-label="ログインしている端末の一覧">
      <thead>
        <tr>
          <th scope="col">ログインした日時</th>
          <th scope="col">期限</th>
          <th scope="col">操作</th>
        </tr>
      </thead>
      <tbody>
        {sessions.map((s) => (
          <tr key={s.id}>
            <th scope="row">
              {formatDateTime(s.createdAt)}
              {s.current ? (
                <span className="cell-sub">
                  <Badge tone="active">いまの端末</Badge>
                </span>
              ) : null}
            </th>
            <td>{formatDateTime(s.expiresAt)}</td>
            <td className="cell-actions cell-wrap">{action(s)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );

  const cards = () =>
    sessions.map((s) => (
      <div className="deal-card" key={s.id}>
        <div className="dc-main">
          <span className="dc-title" data-aidd-copy="label">
            {formatDateTime(s.createdAt)}にログイン
          </span>
          <span className="dc-sub" data-aidd-copy="value">
            期限: {formatDateTime(s.expiresAt)}
          </span>
          <div className="demo-row">{action(s)}</div>
        </div>
        <div className="dc-right">{s.current ? <Badge tone="active">いまの端末</Badge> : null}</div>
      </div>
    ));

  // いまの端末の行は必ず在る (この画面を開いているログイン)。0 件になるのは、読み込みの間に切れたときだけ
  if (sessions.length === 0) {
    return (
      <div className="caution-panel">
        <p data-aidd-copy="next_action">ログインの記録が見つかりませんでした。画面を読み込み直してください。</p>
      </div>
    );
  }
  return (
    <div className="card">
      <ResponsiveList table={table} cards={cards} />
    </div>
  );
}

// --- 確認コード -------------------------------------------------------------------------------

function TotpPanel({ viewer, onDone }: { viewer: Viewer; onDone: () => Promise<void> }) {
  const toast = useToast();
  const [redo, setRedo] = useState(false);

  const done = async () => {
    toast.show({ tone: "success", message: "確認コードを登録しました", sub: "次のログインから、新しい鍵の 6 桁を使います。" });
    setRedo(false);
    await onDone();
  };

  // 登録し直しを途中でやめた人 (前の鍵は消え、新しい鍵をまだ確かめていない)。この画面は使えるが、次のログインで止まる
  if (!viewer.twoFactorEnabled) {
    return (
      <>
        <div className="caution-panel" role="status">
          <p data-aidd-copy="irreversible_warning">
            確認コードの鍵が登録されていません。登録し直しを途中でやめると、こうなります。いま登録しないと、次のログインで鍵の登録から始まります。
          </p>
        </div>
        <div className="card card-pad account-totp">
          <EnrollTotp mode="enroll" hasPassword={viewer.hasPassword} onDone={done} />
        </div>
      </>
    );
  }

  if (!redo) {
    return (
      <>
        <p data-aidd-copy="next_action">
          ログインのたびに、認証アプリの 6 桁を使います。スマートフォンを替えたときや、認証アプリの登録を消してしまったときは、ここで登録し直してください。
        </p>
        <div className="demo-row">
          <Badge tone="success">登録済み</Badge>
          <button type="button" className="btn btn-secondary" onClick={() => setRedo(true)}>
            確認コードを登録し直す
          </button>
        </div>
      </>
    );
  }

  return (
    <div className="card card-pad account-totp">
      <EnrollTotp mode="redo" hasPassword={viewer.hasPassword} onDone={done} onCancel={() => setRedo(false)} />
    </div>
  );
}
