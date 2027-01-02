// パスワードの長さの決まり (ここが正本)。import の無い pure な module なので、画面 (web/) も値として読む。
//
// Better Auth の emailAndPassword (src/auth/options.ts) にそのまま渡し、検査は Better Auth が行う。
// 画面はここの値で同じ検査をして往復を減らし、欄の近くに決まりを出す (web/logic.ts の passwordErrors)。
// 長さは Better Auth と同じく String の length (UTF-16 の単位) で数える。値は Better Auth の既定と同じ。

export const PASSWORD_MIN = 8;
export const PASSWORD_MAX = 128;
