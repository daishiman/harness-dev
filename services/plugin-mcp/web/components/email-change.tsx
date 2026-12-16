// メールアドレスの変更の申請 (本人)。アカウントの画面が使う。扱う範囲の正本は docs/personal-data.md の 1b。
//
// メールアドレスは許可リストの鍵なので、本人だけでは変えられない。ここでは申請するだけで、管理者が利用者の画面で
// 承認すると変わる (承認されるまでは今のアドレスのまま)。申請は 1 人 1 件で、申請し直すと前の申請は置き換わる。
// 取り下げは、もう一度申請すれば戻るので確認を挟まない。
// 承認すると Google の結び付きが外れる。Google でログインする人は、次から新しいアドレスの Google アカウントで入る。
// password・確認コード・権限・MCP の接続・いまのログインは、承認の後もそのまま。
// 欄の検査と誤りの文は logic.ts の emailChangeError・emailChangeFieldError が正本。

import { useId, useRef, useState } from "react";
import type { FormEvent } from "react";
import { api, EMAIL_CHANGE_KEEP_DAYS } from "../api.ts";
import type { EmailChangeRequest, LoginMethod } from "../api.ts";
import { formatDateTime } from "../format.ts";
import { emailChangeError, emailChangeFieldError } from "../logic.ts";
import { asFailure, Badge, BusyButton, LoadFailed, Loading, useLoad, useToast } from "../ui.tsx";

/**
 * 申請の欄、または待っている申請。枠 (card) と見出しは呼ぶ側が持つ。
 * current は今のアドレス。logins はログインの方法 (読み込み中は null で、どちらの方法の案内も出す)。
 * onSettled は「申請がもう無かった」とき (管理者が承認か却下をした後) に呼ぶ。今のアドレスを読み直すのに使う。
 */
export function EmailChange({
  current,
  logins,
  onSettled,
}: {
  current: string;
  logins: readonly LoginMethod[] | null;
  onSettled: () => void;
}) {
  const { load, reload } = useLoad(api.myEmailChange);
  return (
    <>
      <dl className="def-list account-who">
        <dt>今のアドレス</dt>
        <dd data-aidd-copy="value">{current}</dd>
      </dl>
      {load.state === "loading" ? <Loading /> : null}
      {load.state === "failed" ? <LoadFailed error={load.error} onRetry={reload} /> : null}
      {load.state === "ready" ? (
        load.data.request === null ? (
          <RequestForm current={current} onDone={reload} />
        ) : (
          <PendingRequest
            request={load.data.request}
            onDone={(gone) => {
              reload();
              if (gone) onSettled();
            }}
          />
        )
      ) : null}
      <AfterApproval logins={logins} />
    </>
  );
}

// --- 申請の欄 -------------------------------------------------------------------------------

function RequestForm({ current, onDone }: { current: string; onDone: () => void }) {
  const id = useId();
  const toast = useToast();
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement | null>(null);
  const inputId = `${id}-email`;
  const errId = `${inputId}-err`;
  const hintId = `${inputId}-hint`;

  // 誤りを出したら欄へ移る (読み上げでも、どこを直すかが分かる)。送っている間も欄は止めず、ボタンだけ止める
  const reveal = (text: string) => {
    setError(text);
    input.current?.focus();
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const found = emailChangeError(value, current);
    if (found !== null) {
      reveal(found);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const r = await api.requestEmailChange(value);
      setValue("");
      toast.show(
        r.changed
          ? {
              tone: "success",
              message: "メールアドレスの変更を申請しました",
              sub: `管理者が承認すると ${r.request.newEmail} に変わります。それまでは今のアドレスのままです。`,
            }
          : { tone: "success", message: "同じ申請が、もう出ていました", sub: "管理者の承認を待っています。" },
      );
      onDone();
    } catch (err) {
      const field = emailChangeFieldError(asFailure(err).code);
      if (field !== null) reveal(field);
      else toast.fail(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="account-email-form" onSubmit={(e) => void submit(e)} noValidate>
      <p data-aidd-copy="next_action">
        新しいメールアドレスを申請すると、管理者が確かめてから承認します。承認されるまでは、今のアドレスでログインしてください。
      </p>
      <div className="field">
        <label htmlFor={inputId}>新しいメールアドレス</label>
        <input
          id={inputId}
          ref={input}
          type="email"
          inputMode="email"
          autoComplete="email"
          value={value}
          placeholder="例: hana.yamamoto@example.com"
          aria-invalid={error !== null}
          aria-describedby={error !== null ? `${errId} ${hintId}` : hintId}
          onChange={(e) => {
            const v = e.target.value;
            setValue(v);
            // 直った誤りだけを消す (入力の途中で新しい誤りは出さない。出すのは送ったとき)
            if (error !== null && emailChangeError(v, current) === null) setError(null);
          }}
        />
        <p className="field-hint" id={hintId} data-aidd-copy="next_action">
          打ち間違えると、そのアドレスではログインできません。送る前に、もう一度見直してください。
        </p>
        {error !== null ? (
          <p className="error-msg" id={errId} data-aidd-copy="field_error_with_recovery">
            {error}
          </p>
        ) : null}
      </div>
      <div className="demo-row">
        <BusyButton type="submit" className="btn btn-primary" busy={busy} busyLabel="申請しています">
          変更を申請する
        </BusyButton>
      </div>
    </form>
  );
}

// --- 待っている申請 ---------------------------------------------------------------------------

/** onDone の gone は「申請がもう無かった」(管理者が承認か却下をした後)。 */
function PendingRequest({ request, onDone }: { request: EmailChangeRequest; onDone: (gone: boolean) => void }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);

  const cancel = async () => {
    setBusy(true);
    let gone = false;
    try {
      const r = await api.cancelEmailChange();
      gone = !r.cancelled;
      toast.show(
        r.cancelled
          ? { tone: "success", message: "申請を取り下げました", sub: "メールアドレスは今のままです。" }
          : {
              tone: "success",
              message: "申請は、もうありませんでした",
              sub: "管理者が承認か却下をした後でした。上の「今のアドレス」を確かめてください。",
            },
      );
    } catch (e) {
      toast.fail(e);
    } finally {
      setBusy(false);
      onDone(gone);
    }
  };

  return (
    <>
      <div className="demo-row">
        <Badge tone="active">管理者の承認を待っています</Badge>
      </div>
      <dl className="def-list account-who">
        <dt>新しいアドレス</dt>
        <dd data-aidd-copy="value">{request.newEmail}</dd>
        <dt>申請した日時</dt>
        <dd data-aidd-copy="value">{formatDateTime(request.createdAt)}</dd>
      </dl>
      <p data-aidd-copy="next_action">
        承認されるまでは、今のアドレスでログインしてください。アドレスを打ち間違えたときは、取り下げてから申請し直してください。申請から {EMAIL_CHANGE_KEEP_DAYS} 日たっても承認されないと、申請は消えます。
      </p>
      <div className="demo-row">
        <BusyButton className="btn btn-secondary" busy={busy} busyLabel="取り下げています" onClick={() => void cancel()}>
          申請を取り下げる
        </BusyButton>
      </div>
    </>
  );
}

// --- 承認の後のこと -------------------------------------------------------------------------------

/** 承認の後にログインの仕方がどう変わるか。ログインの方法が分かれば、その人に当てはまる文だけを出す。 */
function AfterApproval({ logins }: { logins: readonly LoginMethod[] | null }) {
  const google = logins === null || logins.includes("google");
  const password = logins === null || logins.includes("password");
  return (
    <>
      {google ? (
        <p className="field-hint" data-aidd-copy="next_action">
          Google でログインしている人は、承認の後は、新しいアドレスの Google アカウントでログインしてください。今のアドレスの Google アカウントでは、入れなくなります。
        </p>
      ) : null}
      {password ? (
        <p className="field-hint" data-aidd-copy="next_action">
          パスワードでログインしている人は、承認の後は、新しいアドレスと今のパスワードでログインします。
        </p>
      ) : null}
      <p className="field-hint" data-aidd-copy="next_action">
        確認コード・使えるプラグイン・MCP の接続は、承認の後もそのまま使えます。いまのログインも続きます。
      </p>
    </>
  );
}
