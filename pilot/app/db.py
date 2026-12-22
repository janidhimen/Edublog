"""SQLite storage. One short-lived connection per operation."""
import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS circulars (
  id INTEGER PRIMARY KEY, url TEXT UNIQUE NOT NULL, title TEXT NOT NULL,
  number TEXT NOT NULL, issued_on TEXT NOT NULL, section TEXT NOT NULL,
  sha256 TEXT NOT NULL, found_at TEXT DEFAULT CURRENT_TIMESTAMP,
  -- new: downloaded; draft: read by AI, waiting for staff; approved; hidden
  status TEXT NOT NULL DEFAULT 'new',
  summary_en TEXT DEFAULT '', summary_gu TEXT DEFAULT '', details_en TEXT DEFAULT '',
  key_dates TEXT DEFAULT '', unclear TEXT DEFAULT '', error TEXT DEFAULT '', reviewed_at TEXT
);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY, session TEXT NOT NULL, question TEXT NOT NULL,
  answer TEXT NOT NULL DEFAULT '', helpful INTEGER, referred TEXT DEFAULT '',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS messages_session ON messages(session, id);
CREATE TABLE IF NOT EXISTS checks (
  id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, ok INTEGER NOT NULL, note TEXT NOT NULL
);
"""


@contextmanager
def connect():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DATA_DIR / "pilot.db", timeout=15)
    con.row_factory = sqlite3.Row
    try:
        con.executescript(SCHEMA)
        with con:
            yield con
    finally:
        con.close()
