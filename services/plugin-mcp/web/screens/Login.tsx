// ログイン (T08)。password か Google でログインし、確認コード (TOTP) を通るまで先へ進めない。
//
// 段は viewer から決まる (画面は判定しない):
//   viewer が無い            → ログインの方法を選ぶ (Better Auth の session があるのに viewer が無い = 許可が無い)
//   password の後に 2FA の要求 → 確認コードを入れる (まだ session は無い)
//   viewer はあるが mfa が無い → 登録済みなら確認コード、未登録なら鍵の登録から
// 済んだら、MCP の接続の承認 (/authorize) から来た人はそこへ戻し、それ以外は画面を読み直す。
// 題のサービス名は、まだ誰か分からない間は member と同じ名前にする (logic.ts の serviceName)。

import { useId, useState } from "react";
import type { FormEvent } from "react";
import { auth } from "../api.ts";
import type { SessionInfo, Viewer } from "../api.ts";
import { CodeForm, EnrollTotp } from "../components/totp.tsx";
import { isDenied, safeNext, serviceName } from "../logic.ts";
import { asFailure, BusyButton } from "../ui.tsx";

interface LoginProps {
  session: SessionInfo;
  hasAuthSession: boolean;
  refresh: () => Promise<void>;
}

function query(name: string): string | null {
  return typeof location === "undefined" ? null : new URLSearchParams(location.search).get(name);
}

export function Login({ session, hasAuthSession, refresh }: LoginProps) {
  const [codeStep, setCodeStep] = useState(false);
  const next = safeNext(query("next"));
  const viewer = session.viewer;

  const done = async () => {
    if (next !== null) {
      location.assign(next);
      return;
    }
    // query (?error= など) だけを落とす。path は App の状態と合わせたままにする (ここで /login に変えると、
    // App の path と URL が食い違い、ログインの後も URL が /login のまま残る)。
    history.replaceState(null, "", location.pathname);
    await refresh();
  };

  let body;
  if (isDenied(query("error"), hasAuthSession, viewer)) {
    body = <Denied hasAuthSession={hasAuthSession} refresh={refresh} />;
  } else if (viewer !== null) {
    body = viewer.twoFactorEnabled ? <VerifyCode onDone={done} /> : <EnrollStep viewer={viewer} onDone={done} />;
  } else if (codeStep) {
    body = <VerifyCode onDone={done} />;
  } else {
    body = <SignIn login={session.login} next={next} onPasswordOk={(needCode) => (needCode ? setCodeStep(true) : void refresh())} />;
  }

  return (
    <section data-aidd-screen="login" className="login">
      <h1 className="page-title">{serviceName(viewer === null ? null : viewer.role)}</h1>
      {next !== null ? (
        <p data-aidd-copy="next_action">MCP の接続を承認するために、先にログインしてください。済んだら承認の画面に戻ります。</p>
      ) : null}
      {body}
    </section>
  );
}

// --- 許可が無い ----------------------------------------------------------------------------

function Denied({ hasAuthSession, refresh }: { hasAuthSession: boolean; refresh: () => Promise<void> }) {
  const [busy, setBusy] = useState(false);
  const retry = async () => {
    setBusy(true);
    try {
      if (hasAuthSession) await auth.signOut();
    } catch {
      // ログアウトに失敗しても、ログインの画面には戻す (session は期限で消える)
    } finally {
      history.replaceState(null, "", location.pathname);
      await refresh();
      setBusy(false);
    }
  };
  return (
    <div className="card card-pad">
      <div className="caution-panel" role="alert">
        <p data-aidd-copy="heading">このアカウントには利用の許可がありません</p>
        <p data-aidd-copy="next_action">管理者に、利用者として追加されているか確かめてもらってください。別のアカウントでログインし直すこともできます。</p>
      </div>
      <div className="demo-row">
        <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => void retry()}>
          別のアカウントでログインする
        </button>
      </div>
    </div>
  );
}

// --- ログインの方法 ------------------------------------------------------------------------

function SignIn({
  login,
  next,
  onPasswordOk,
}: {
  login: SessionInfo["login"];
  next: string | null;
  onPasswordOk: (needCode: boolean) => void;
}) {
  const id = useId();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState<"password" | "google" | null>(null);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (email.trim() === "" || password === "") {
      setError("メールアドレスとパスワードの両方を入力してください。");
      return;
    }
    setBusy("password");
    setError(null);
    try {
      const r = await auth.signInEmail(email.trim(), password);
      onPasswordOk(r.twoFactorRedirect === true);
    } catch (err) {
      const f = asFailure(err);
      setError(`${f.message}${f.next}`);
    } finally {
      setBusy(null);
    }
  };

  const google = async () => {
    setBusy("google");
    setError(null);
    const back = next === null ? "/login" : `/login?next=${encodeURIComponent(next)}`;
    try {
      const r = await auth.signInGoogle(back, "/login?error=denied");
      if (typeof r.url === "string") location.assign(r.url);
    } catch (err) {
      const f = asFailure(err);
      setError(`${f.message}${f.next}`);
      setBusy(null);
    }
  };

  if (!login.password && !login.google) {
    return (
      <div className="card card-pad">
        <div className="caution-panel" role="alert">
          <p data-aidd-copy="heading">ログインの方法が設定されていません</p>
          <p data-aidd-copy="next_action">管理者が Google の Client ID と Secret を登録すると、ここに Google でのログインが出ます。</p>
        </div>
      </div>
    );
  }

  return (
    <div className="card card-pad login-card">
      {login.google ? (
        <div className="demo-row">
          <BusyButton
            className="btn btn-primary"
            busy={busy === "google"}
            busyLabel="Google に移っています"
            disabled={busy !== null}
            onClick={() => void google()}
          >
            Google でログインする
          </BusyButton>
        </div>
      ) : null}
      {login.password ? (
        <form onSubmit={(e) => void submit(e)} noValidate>
          <h2 className="section-heading">メールアドレスとパスワード</h2>
          <div className="field">
            <label htmlFor={`${id}-email`}>メールアドレス</label>
            <input
              id={`${id}-email`}
              type="email"
              autoComplete="username"
              inputMode="email"
              placeholder="name@company.co.jp"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor={`${id}-password`}>パスワード</label>
            <input
              id={`${id}-password`}
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          {error !== null ? (
            <p className="error-msg" role="alert" data-aidd-copy="field_error_with_recovery">
              {error}
            </p>
          ) : null}
          <div className="demo-row">
            <BusyButton
              type="submit"
              className={login.google ? "btn btn-secondary" : "btn btn-primary"}
              busy={busy === "password"}
              busyLabel="ログインしています"
              disabled={busy !== null}
            >
              ログインする
            </BusyButton>
          </div>
        </form>
      ) : error !== null ? (
        <p className="error-msg" role="alert" data-aidd-copy="field_error_with_recovery">
          {error}
        </p>
      ) : null}
    </div>
  );
}

// --- 確認コード ----------------------------------------------------------------------------
// 入力の form と鍵の登録は web/components/totp.tsx (アカウントの画面の「登録し直す」と同じ部品)。

function VerifyCode({ onDone }: { onDone: () => Promise<void> }) {
  return (
    <div className="card card-pad login-card">
      <CodeForm title="確認コードを入力する" lead="認証アプリに今出ている 6 桁を入力してください。" onDone={onDone} />
    </div>
  );
}

function EnrollStep({ viewer, onDone }: { viewer: Viewer; onDone: () => Promise<void> }) {
  return (
    <div className="card card-pad login-card">
      <EnrollTotp mode="enroll" hasPassword={viewer.hasPassword} onDone={onDone} />
    </div>
  );
}
