import sqlite3
from contextlib import contextmanager
from datetime import date, datetime

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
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

CREATE TABLE IF NOT EXISTS card_state (
  chunk_id INTEGER PRIMARY KEY REFERENCES chunks(id) ON DELETE CASCADE,
  due TEXT NOT NULL,
  interval_days REAL NOT NULL DEFAULT 0,
  ease REAL NOT NULL DEFAULT 2.5,
  reps INTEGER NOT NULL DEFAULT 0,
  lapses INTEGER NOT NULL DEFAULT 0,
  last_review TEXT,
  leech INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
  grade INTEGER NOT NULL,
  reviewed_at TEXT NOT NULL,
  interval_before REAL NOT NULL,
  interval_after REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_logs (
  date TEXT PRIMARY KEY,
  listen INTEGER NOT NULL DEFAULT 0,
  chunks INTEGER NOT NULL DEFAULT 0,
  shadow INTEGER NOT NULL DEFAULT 0,
  speak INTEGER NOT NULL DEFAULT 0,
  completed INTEGER NOT NULL DEFAULT 0,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recordings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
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
  content TEXT NOT NULL,
  converted INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_results (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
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
        conn.executescript(SCHEMA)
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(chunks)").fetchall()}
        if "audio_file" not in cols:
            conn.execute("ALTER TABLE chunks ADD COLUMN audio_file TEXT NOT NULL DEFAULT ''")
        mod_cols = {r["name"] for r in conn.execute("PRAGMA table_info(modules)").fetchall()}
        for col in ("material_text", "material_audio"):
            if col not in mod_cols:
                conn.execute(f"ALTER TABLE modules ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")


def get_setting(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO settings(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
