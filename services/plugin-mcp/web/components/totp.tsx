// 確認コード (TOTP) の部品。ログインの画面 (初めての登録・入力) とアカウントの画面 (登録し直す) が使う。
//
// 鍵は Better Auth の two-factor が作る。画面は otpauth の URI から鍵の文字を出すだけで、backup code は出さない。
// 登録し直すときは disable → enable → verify-totp の順に呼ぶ (enable は、確かめ済みの鍵があると TOTP_ALREADY_ENABLED で断る)。
// disable は session を作り直すが、mfa の印は引き継ぐので、途中でやめても管理画面からは追い出されない。
// その代わり次のログインでは、鍵の登録から始まる (Login の EnrollTotp)。

import { useId, useRef, useState } from "react";
import type { FormEvent } from "react";
import { auth } from "../api.ts";
import { groupSecret, normalizeOtp, totpSecretFromUri } from "../logic.ts";
import { asFailure, BusyButton } from "../ui.tsx";

/** 6 桁を入れて確かめる。通ると session に mfa の印が付き、onDone を呼ぶ。 */
export function CodeForm({ title, lead, onDone }: { title: string; lead: string; onDone: () => Promise<void> }) {
  const id = useId();
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const otp = normalizeOtp(code);
    if (otp === null) {
      setError("確認コードは 6 桁の数字で入力してください。");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await auth.verifyTotp(otp);
      await onDone();
    } catch (err) {
      const f = asFailure(err);
      setError(`${f.message}${f.next}`);
      setBusy(false);
    }
  };

  return (
    <form onSubmit={(e) => void submit(e)} noValidate>
      <h2 className="section-heading">{title}</h2>
      <p data-aidd-copy="next_action">{lead}</p>
      <div className="field">
        <label htmlFor={id}>確認コード (6 桁)</label>
        <input
          id={id}
          type="text"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={8}
          value={code}
          aria-invalid={error !== null}
          onChange={(e) => {
            setCode(e.target.value);
            setError(null);
          }}
        />
      </div>
      {error !== null ? (
        <p className="error-msg" role="alert" data-aidd-copy="field_error_with_recovery">
          {error}
        </p>
      ) : null}
      <div className="demo-row">
        <BusyButton type="submit" className="btn btn-primary" busy={busy} busyLabel="確かめています">
          確かめる
        </BusyButton>
      </div>
    </form>
  );
}

/** 画面ごとに違う文。手順と鍵の出し方は同じ。 */
const TEXT = {
  enroll: {
    title: "確認コードを登録する",
    lead: "このサービスは全員に確認コードを使ってもらいます。スマートフォンの認証アプリ (Google Authenticator など) を用意してください。",
    start: "鍵を作る",
  },
  redo: {
    title: "確認コードを登録し直す",
    lead: "スマートフォンを替えたときや、認証アプリの登録を消してしまったときに使います。新しい鍵を作ると、今の鍵は使えなくなります。",
    start: "今の鍵を消して、新しい鍵を作る",
  },
} as const;

/**
 * 鍵を作って認証アプリに入れ、6 桁で確かめるまで。枠 (card) は呼ぶ側が持つ。
 *   - enroll: まだ鍵が無い人 (ログインの途中、または登録し直しを途中でやめた人)
 *   - redo: 鍵がある人が登録し直す (今の鍵を消してから作る)
 */
export function EnrollTotp({
  mode,
  hasPassword,
  onDone,
  onCancel,
}: {
  mode: "enroll" | "redo";
  hasPassword: boolean;
  onDone: () => Promise<void>;
  /** 鍵を作る前に、やめるボタンを出す (アカウントの画面)。 */
  onCancel?: () => void;
}) {
  const id = useId();
  const [password, setPassword] = useState("");
  const [uri, setUri] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // 今の鍵を消し終えたか。enable だけが失敗したときに、もう一度押しても disable を繰り返さない
  const cleared = useRef(mode === "enroll");
  const text = TEXT[mode];

  const start = async (e: FormEvent) => {
    e.preventDefault();
    if (hasPassword && password === "") {
      setError("パスワードを入力してください。");
      return;
    }
    setBusy(true);
    setError(null);
    const pw = hasPassword ? password : undefined;
    try {
      if (!cleared.current) {
        await auth.disableTotp(pw);
        cleared.current = true;
      }
      const r = await auth.enableTotp(pw);
      setUri(r.totpURI);
      setPassword("");
    } catch (err) {
      const f = asFailure(err);
      setError(`${f.message}${f.next}`);
    } finally {
      setBusy(false);
    }
  };

  if (uri !== null) return <KeyStep uri={uri} warnCleared={mode === "redo"} onDone={onDone} />;

  return (
    <form onSubmit={(e) => void start(e)} noValidate>
      <h2 className="section-heading">{text.title}</h2>
      <p data-aidd-copy="next_action">{text.lead}</p>
      {hasPassword ? (
        <div className="field">
          <label htmlFor={id}>本人の確認のため、パスワード</label>
          <input id={id} type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
      ) : null}
      {error !== null ? (
        <p className="error-msg" role="alert" data-aidd-copy="field_error_with_recovery">
          {error}
        </p>
      ) : null}
      <div className="demo-row">
        {onCancel === undefined ? null : (
          <button type="button" className="btn btn-tertiary" disabled={busy} onClick={onCancel}>
            やめる
          </button>
        )}
        <BusyButton type="submit" className="btn btn-primary" busy={busy} busyLabel="鍵を作っています">
          {text.start}
        </BusyButton>
      </div>
    </form>
  );
}

/** 鍵を認証アプリに入れ、出てきた 6 桁で確かめる段。 */
function KeyStep({ uri, warnCleared, onDone }: { uri: string; warnCleared: boolean; onDone: () => Promise<void> }) {
  const secret = totpSecretFromUri(uri);
  return (
    <>
      <h2 className="section-heading">認証アプリに鍵を入れる</h2>
      {warnCleared ? (
        <div className="caution-panel">
          <p data-aidd-copy="irreversible_warning">
            前の鍵は、もう使えません。この画面を閉じる前に、新しい鍵を入れて 6 桁を確かめてください。閉じたときは、次のログインで鍵の登録から始まります。
          </p>
        </div>
      ) : null}
      <p data-aidd-copy="next_action">
        認証アプリで鍵を手で入れるときは、次の文字を入れてください。このスマートフォンで開いているときは、下のボタンで認証アプリを開けます。
      </p>
      <dl className="def-list">
        <dt>鍵</dt>
        <dd>
          <code className="totp-secret">{secret === null ? "読み取れませんでした" : groupSecret(secret)}</code>
        </dd>
      </dl>
      <div className="demo-row">
        <a className="btn btn-secondary" href={uri}>
          このスマートフォンの認証アプリで開く
        </a>
      </div>
      <CodeForm title="出てきた 6 桁を入れる" lead="認証アプリに鍵を入れると 6 桁の数字が出ます。それを入力すると登録が終わります。" onDone={onDone} />
    </>
  );
}
