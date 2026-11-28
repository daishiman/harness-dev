-- 日ごとの回数 (認証の無い入口を何度も呼ばれて、1 日の無料枠を使い切られないようにする)。
-- name = 'register': /register の試行の回数。KV の書込み (1,000 回/日) を登録だけで使い切らせない。
-- 1 日の上限は src/oauth/register.ts の REGISTER_DAILY_CAP。前日までの行は Cron が消す。
CREATE TABLE counters (
  day TEXT NOT NULL,
  name TEXT NOT NULL,
  n INTEGER NOT NULL,
  PRIMARY KEY (day, name)
) WITHOUT ROWID;
