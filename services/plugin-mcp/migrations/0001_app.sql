-- アプリの表。認可の3点 (E6 利用者の status・E10 grant・E8 公開) と監査・稼働状況を持つ。
-- Better Auth の表 (user / session / account / verification / twoFactor / rateLimit) は 0002 にある。

-- 許可リスト (E7) と利用者の状態 (E6)。email は小文字で持つ。
CREATE TABLE users (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended')),
  role TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('admin', 'member')),
  created_at INTEGER NOT NULL
);

-- プラグイン。「公開」は published の切替だけを指す (E8)。
CREATE TABLE plugins (
  id TEXT PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  published INTEGER NOT NULL DEFAULT 0 CHECK (published IN (0, 1)),
  updated_at INTEGER NOT NULL
);

-- 利用者×プラグインの権限 (E10)。行があれば付与、無ければ取消。
CREATE TABLE grants (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  plugin_id TEXT NOT NULL REFERENCES plugins(id) ON DELETE CASCADE,
  granted_by TEXT,
  created_at INTEGER NOT NULL,
  PRIMARY KEY (user_id, plugin_id)
) WITHOUT ROWID;

-- 監査ログ。id は単調増加で、日時の索引は持たない (日付と id の対応は day_marks)。
-- corr は token の hash の先頭 (相関 id)。管理者の操作では 1 回の操作 (一括を含む) ごとの id。
-- actor は管理者の操作をした人の users.id (MCP・OAuth の行は NULL)。
-- ログには内部 ID だけを書き、email は書かない。
CREATE TABLE audit_log (
  id INTEGER PRIMARY KEY,
  at INTEGER NOT NULL,
  event TEXT NOT NULL,
  user_id TEXT,
  plugin_id TEXT,
  method TEXT,
  allowed INTEGER NOT NULL,
  reason TEXT,
  corr TEXT,
  actor TEXT
);
CREATE INDEX audit_log_user ON audit_log (user_id, id);

-- 日付 (UTC) ごとの最初の監査ログ id。Cron が書く。
CREATE TABLE day_marks (
  day TEXT PRIMARY KEY,
  first_id INTEGER NOT NULL
) WITHOUT ROWID;

-- 前日の稼働状況。管理 UI の稼働状況の画面はこの表だけを読む。
CREATE TABLE usage_daily (
  day TEXT PRIMARY KEY,
  calls INTEGER NOT NULL,
  denied INTEGER NOT NULL,
  d1_rows_written INTEGER NOT NULL,
  db_size_bytes INTEGER NOT NULL,
  kv_writes_est INTEGER NOT NULL,
  purge_backlog INTEGER NOT NULL,
  warnings TEXT NOT NULL DEFAULT '[]',
  computed_at INTEGER NOT NULL
) WITHOUT ROWID;
