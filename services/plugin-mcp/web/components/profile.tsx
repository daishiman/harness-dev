// 名前と所属の欄。利用者の画面 (管理者) の「追加」と「名前と所属を直す」、アカウントの画面 (本人) の
// 「名前と所属を直す」が同じものを使う。値は管理者も本人も入れられる (扱う個人情報の正本は docs/personal-data.md の 1)。
// 欄・検査・誤りの消し方・注意の文は、誰が入れるかに依らない。違うのは送り先だけ
// (管理者は PUT /api/users/:id/profile、本人は PATCH /api/me/profile。サーバーの検査はどちらも setUserProfile)。
// 文字の決まり (長さ・タブや改行を使わない) は logic.ts の profileTextError、上限は api.ts の NAME_MAX・ORG_MAX が正本。

import { useId } from "react";
import { NAME_MAX, ORG_MAX } from "../api.ts";
import { profileTextError } from "../logic.ts";

/**
 * 名前と所属の欄の近くに出す注意。何のために持ち、何を入れないかを、入れる人の目の前で言う。
 * 本人が入れた値も管理者が付与の判断に使うことと、変えたことが監査ログに残ることも言う (docs/personal-data.md の 1)。
 */
const PROFILE_NOTE =
  "名前と所属は、管理者がプラグインを付けてよい人かを判断するためだけに使います。変えたことは監査ログに残ります (名前と所属の値は残しません)。電話番号・住所・社員番号などは入れないでください。";

export interface ProfileValue {
  name: string;
  org: string;
}

export interface ProfileErrors {
  name: string | null;
  org: string | null;
}

export const NO_ERRORS: ProfileErrors = { name: null, org: null };

export function checkProfile(v: ProfileValue): ProfileErrors {
  return { name: profileTextError(v.name, NAME_MAX, "名前"), org: profileTextError(v.org, ORG_MAX, "所属") };
}

/** 入力し直して直った欄の誤りだけを消す (送る前は新しい誤りを出さない。出すのは送ったとき)。 */
export function clearFixed(pe: ProfileErrors, next: ProfileValue, key: keyof ProfileValue): ProfileErrors {
  return pe[key] !== null && checkProfile(next)[key] === null ? { ...pe, [key]: null } : pe;
}

export function ProfileFields({
  value,
  errors,
  onChange,
  disabled,
}: {
  value: ProfileValue;
  errors: ProfileErrors;
  onChange: (next: ProfileValue, field: keyof ProfileValue) => void;
  disabled?: boolean;
}) {
  const id = useId();
  const noteId = `${id}-note`;
  const field = (key: keyof ProfileValue, label: string, max: number, placeholder: string, autoComplete: string) => {
    const inputId = `${id}-${key}`;
    const errId = `${inputId}-err`;
    const error = errors[key];
    return (
      <div className="field">
        <label htmlFor={inputId}>{label}</label>
        <input
          id={inputId}
          type="text"
          value={value[key]}
          placeholder={placeholder}
          autoComplete={autoComplete}
          maxLength={max}
          disabled={disabled}
          aria-invalid={error !== null}
          aria-describedby={error !== null ? `${errId} ${noteId}` : noteId}
          onChange={(e) => onChange({ ...value, [key]: e.target.value }, key)}
        />
        {error !== null ? (
          <p className="error-msg" id={errId} data-aidd-copy="field_error_with_recovery">
            {error}
          </p>
        ) : null}
      </div>
    );
  };
  return (
    <>
      <div className="field-pair">
        {field("name", "名前", NAME_MAX, "例: 山本 花", "off")}
        {field("org", "所属", ORG_MAX, "例: 開発部 / 外部委託 (制作会社)", "off")}
      </div>
      <p className="field-hint" id={noteId} data-aidd-copy="next_action">
        {PROFILE_NOTE}
      </p>
    </>
  );
}
