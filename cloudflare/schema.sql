CREATE TABLE IF NOT EXISTS users (
  account_hash TEXT PRIMARY KEY,
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL,
  app_version TEXT,
  platform TEXT,
  locale TEXT
);
CREATE INDEX IF NOT EXISTS users_last_seen_idx ON users(last_seen);
