// パスワードの部品。アカウントの画面が使う (パスワードでログインする人には変える欄、Google の人には案内)。
//
// 変える経路は POST /api/me/password だけ (確認コードを通った session か検査し、監査に残す)。
// Better Auth の /api/auth/change-password は 404 にしてある (src/auth/routes.ts の一覧に入れていない)。
// この端末はログインしたまま、ほかの端末のログインはサーバーが終わらせる。MCP の接続は切らない。
// 欄の検査と誤りの文は logic.ts の passwordErrors・passwordFieldError、長さの決まりは src/auth/password-policy.ts が正本。

import { useId, useRef, useState } from "react";
import type { FormEvent } from "react";
import { api } from "../api.ts";
import { formatInt } from "../format.ts";
import {
  clearFixedPassword,
  hasPasswordErrors,
  NO_PASSWORD_ERRORS,
  PASSWORD_RULE,
  passwordErrors,
  passwordFieldError,
} from "../logic.ts";
import type { PasswordErrors, PasswordInput } from "../logic.ts";
import { asFailure, BusyButton, useToast } from "../ui.tsx";

const EMPTY: PasswordInput = { current: "", next: "", confirm: "" };
const ORDER: (keyof PasswordInput)[] = ["current", "next", "confirm"];

/** 変えた後に出す 2 行目。終わらせた件数と、変わらないもの (この端末と MCP の接続) を言う。 */
function changedSub(ended: number): string {
  const kept = "この端末のログインと MCP の接続は、そのままです。";
  return ended > 0 ? `ほかの端末のログインを ${formatInt(ended)} 件終わらせました。${kept}` : kept;
}

/** パスワードを変える欄。枠 (card) と見出しは呼ぶ側が持つ。変えた後に onChanged を呼ぶ (端末の一覧を読み直す)。 */
export function ChangePasswordForm({ onChanged }: { onChanged: () => void }) {
  const id = useId();
  const toast = useToast();
  const [value, setValue] = useState<PasswordInput>(EMPTY);
  const [errors, setErrors] = useState<PasswordErrors>(NO_PASSWORD_ERRORS);
  const [busy, setBusy] = useState(false);
  const inputs = useRef<Partial<Record<keyof PasswordInput, HTMLInputElement | null>>>({});
  const ruleId = `${id}-rule`;

  // 誤りを出したら、最初の誤りの欄へ移る (読み上げでも、どこを直すかが分かる)。
  // 送っている間も欄は止めない (止めると、誤りが返ったときに欄へ移れない)。二重に送らないよう、ボタンだけ止める
  const reveal = (found: PasswordErrors) => {
    setErrors(found);
    const first = ORDER.find((k) => found[k] !== null);
    if (first !== undefined) inputs.current[first]?.focus();
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const found = passwordErrors(value);
    if (hasPasswordErrors(found)) {
      reveal(found);
      return;
    }
    setBusy(true);
    setErrors(NO_PASSWORD_ERRORS);
    try {
      const r = await api.changeMyPassword(value.current, value.next);
      setValue(EMPTY);
      toast.show({ tone: "success", message: "パスワードを変えました", sub: changedSub(r.ended) });
      onChanged();
    } catch (err) {
      const field = passwordFieldError(asFailure(err).code);
      if (field !== null) reveal({ ...NO_PASSWORD_ERRORS, ...field });
      else toast.fail(err);
    } finally {
      setBusy(false);
    }
  };

  const field = (key: keyof PasswordInput, label: string, autoComplete: "current-password" | "new-password") => {
    const inputId = `${id}-${key}`;
    const errId = `${inputId}-err`;
    const error = errors[key];
    const describedBy = [error !== null ? errId : null, key === "next" ? ruleId : null].filter((x) => x !== null).join(" ");
    return (
      <div className="field">
        <label htmlFor={inputId}>{label}</label>
        {/* maxLength は付けない。貼り付けた文字が黙って切られると、覚えたものと違うパスワードになる (長すぎるときは誤りで言う) */}
        <input
          id={inputId}
          ref={(el) => {
            inputs.current[key] = el;
          }}
          type="password"
          autoComplete={autoComplete}
          value={value[key]}
          aria-invalid={error !== null}
          aria-describedby={describedBy === "" ? undefined : describedBy}
          onChange={(e) => {
            const v = { ...value, [key]: e.target.value };
            setValue(v);
            setErrors((prev) => clearFixedPassword(prev, v, key));
          }}
        />
        {key === "next" ? (
          <p className="field-hint" id={ruleId} data-aidd-copy="next_action">
            長さは {PASSWORD_RULE}です。空白も 1 文字に数えます。
          </p>
        ) : null}
        {error !== null ? (
          <p className="error-msg" id={errId} data-aidd-copy="field_error_with_recovery">
            {error}
          </p>
        ) : null}
      </div>
    );
  };

  return (
    <form onSubmit={(e) => void submit(e)} noValidate>
      <p data-aidd-copy="next_action">
        今のパスワードを確かめてから変えます。変えると、ほかの端末のログインは終わります (この端末はログインしたままです)。MCP の接続は切れないので、つないだアプリはそのまま使えます。
      </p>
      {field("current", "今のパスワード", "current-password")}
      {field("next", "新しいパスワード", "new-password")}
      {field("confirm", "新しいパスワード (確認のため、もう一度)", "new-password")}
      <div className="demo-row">
        <BusyButton type="submit" className="btn btn-primary" busy={busy} busyLabel="変えています">
          パスワードを変える
        </BusyButton>
      </div>
    </form>
  );
}

/** Google の人のパスワードを変える場所 (文字でも示し、手で開けるようにする)。 */
export const GOOGLE_SECURITY_URL = "https://myaccount.google.com/security";

/** パスワードを持たない人 (Google でログインする人) への案内。 */
export function GooglePasswordNote() {
  return (
    <>
      <p data-aidd-copy="next_action">
        パスワードは使っていません。Google でログインしています。パスワードは Google のアカウントの画面で変えます。
      </p>
      <div className="demo-row">
        <code className="account-url" data-aidd-copy="value">
          {GOOGLE_SECURITY_URL}
        </code>
        <a className="btn btn-secondary" href={GOOGLE_SECURITY_URL} target="_blank" rel="noopener noreferrer" data-aidd-copy="label">
          Google のアカウントの画面を開く (新しいタブ)
        </a>
      </div>
    </>
  );
}
