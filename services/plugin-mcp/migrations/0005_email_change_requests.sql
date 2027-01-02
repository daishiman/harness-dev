-- メールアドレスの変更の申請 (本人が申請し、管理者が承認する)。
--
-- 扱う個人情報の範囲は docs/personal-data.md の 1b が正本。待っている申請だけを持つ (1 人 1 件)。
-- 承認・却下・取り下げで行を消し、30 日たった申請は毎日の Cron (src/cron/daily.ts) が消す。
-- 利用者を削除すると cascade で消える。
-- 新しいアドレスは users.email と同じく小文字にそろえて入れる (src/api/admin.ts の normalizeEmail)。
-- 監査ログには新しいアドレスも古いアドレスも書かない (audit_log は内部 ID だけを持つ決まりのまま)。
CREATE TABLE email_change_requests (
  user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  new_email TEXT NOT NULL UNIQUE CHECK (length(new_email) BETWEEN 3 AND 254),
  created_at INTEGER NOT NULL
);
