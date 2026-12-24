import sqlite3
from contextlib import contextmanager
from datetime import date, datetime

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  is_admin INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS modules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL UNIQUE,
  domain TEXT NOT NULL,
  title TEXT NOT NULL,
  goal TEXT NOT NULL DEFAULT '',
  week_no INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'planned',
  material_title TEXT NOT NULL DEFAULT '',
  material_url TEXT NOT NULL DEFAULT '',
  material_note TEXT NOT NULL DEFAULT '',
  material_text TEXT NOT NULL DEFAULT '',
  material_audio TEXT NOT NULL DEFAULT '',
  quiz_json TEXT NOT NULL DEFAULT '[]',
  speaking_prompt TEXT NOT NULL DEFAULT '',
  writing_prompt TEXT NOT NULL DEFAULT '',
  roleplay_prompt TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  module_id INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
  position INTEGER NOT NULL DEFAULT 0,
  en TEXT NOT NULL,
  zh TEXT NOT NULL DEFAULT '',
  tip TEXT NOT NULL DEFAULT '',
  archived INTEGER NOT NULL DEFAULT 0,
  audio_file TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_modules (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  module_id INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'planned',
  position INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, module_id)
);

CREATE TABLE IF NOT EXISTS card_state (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
  due TEXT NOT NULL,
  interval_days REAL NOT NULL DEFAULT 0,
  ease REAL NOT NULL DEFAULT 2.5,
  reps INTEGER NOT NULL DEFAULT 0,
  lapses INTEGER NOT NULL DEFAULT 0,
  last_review TEXT,
  leech INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, chunk_id)
);

CREATE TABLE IF NOT EXISTS reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
  grade INTEGER NOT NULL,
  reviewed_at TEXT NOT NULL,
  interval_before REAL NOT NULL,
  interval_after REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_logs (
  user_id INTEGER NOT NULL,
  date TEXT NOT NULL,
  listen INTEGER NOT NULL DEFAULT 0,
  chunks INTEGER NOT NULL DEFAULT 0,
  shadow INTEGER NOT NULL DEFAULT 0,
  speak INTEGER NOT NULL DEFAULT 0,
  completed INTEGER NOT NULL DEFAULT 0,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (user_id, date)
);

CREATE TABLE IF NOT EXISTS recordings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  kind TEXT NOT NULL,
  module_id INTEGER,
  week_no INTEGER,
  date TEXT NOT NULL,
  filename TEXT NOT NULL,
  mime TEXT NOT NULL DEFAULT '',
  duration_sec REAL NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS inbox (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  content TEXT NOT NULL,
  converted INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_results (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  week_no INTEGER NOT NULL,
  module_id INTEGER,
  date TEXT NOT NULL,
  listen_score INTEGER NOT NULL DEFAULT 0,
  speak_fluency INTEGER NOT NULL DEFAULT 0,
  speak_chunks INTEGER NOT NULL DEFAULT 0,
  speak_clarity INTEGER NOT NULL DEFAULT 0,
  speak_completeness INTEGER NOT NULL DEFAULT 0,
  speak_score INTEGER NOT NULL DEFAULT 0,
  recall_score INTEGER NOT NULL DEFAULT 0,
  use_score INTEGER NOT NULL DEFAULT 0,
  total INTEGER NOT NULL DEFAULT 0,
  verdict TEXT NOT NULL,
  action TEXT NOT NULL DEFAULT '',
  notes TEXT NOT NULL DEFAULT '',
  recording_id INTEGER,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_reviews_user ON reviews(user_id);
CREATE INDEX IF NOT EXISTS idx_recordings_user ON recordings(user_id);
CREATE INDEX IF NOT EXISTS idx_inbox_user ON inbox(user_id);
CREATE INDEX IF NOT EXISTS idx_weekly_user ON weekly_results(user_id);
"""


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def today_str() -> str:
    return date.today().isoformat()


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db():
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with db() as conn:
        tables = {
            r["name"]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        }
        if "card_state" in tables and "users" not in tables:
            # v1 single-user schema → v2 multi-user: rebuild progress tables (clean start)
            for t in (
                "card_state",
                "reviews",
                "daily_logs",
                "recordings",
                "inbox",
                "weekly_results",
            ):
                conn.execute(f"DROP TABLE IF EXISTS {t}")
        conn.executescript(SCHEMA)

        cols = {r["name"] for r in conn.execute("PRAGMA table_info(chunks)").fetchall()}
        if "audio_file" not in cols:
            conn.execute("ALTER TABLE chunks ADD COLUMN audio_file TEXT NOT NULL DEFAULT ''")
        mod_cols = {r["name"] for r in conn.execute("PRAGMA table_info(modules)").fetchall()}
        for col in ("material_text", "material_audio"):
            if col not in mod_cols:
                conn.execute(f"ALTER TABLE modules ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
        if "quiz_json" not in mod_cols:
            conn.execute("ALTER TABLE modules ADD COLUMN quiz_json TEXT NOT NULL DEFAULT '[]'")
        um_cols = {r["name"] for r in conn.execute("PRAGMA table_info(user_modules)").fetchall()}
        if "position" not in um_cols:
            conn.execute("ALTER TABLE user_modules ADD COLUMN position INTEGER NOT NULL DEFAULT 0")
            # initialize per-user order from the default roadmap (week_no)
            users = [
                r["user_id"]
                for r in conn.execute("SELECT DISTINCT user_id FROM user_modules").fetchall()
            ]
            for u in users:
                rows = conn.execute(
                    """SELECT um.module_id FROM user_modules um
                       JOIN modules m ON m.id = um.module_id
                       WHERE um.user_id = ? ORDER BY m.week_no, m.id""",
                    (u,),
                ).fetchall()
                for idx, r in enumerate(rows, 1):
                    conn.execute(
                        "UPDATE user_modules SET position = ? WHERE user_id = ? AND module_id = ?",
                        (idx, u, r["module_id"]),
                    )


def get_setting(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO settings(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
