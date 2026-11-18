"""SQLite 연결과 스키마 (계획·실행 로그·공유 카드·코스 반응)."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

from .config import settings

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None
_path: str | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS courses (
  id TEXT PRIMARY KEY, data TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS plans (
  id TEXT PRIMARY KEY, course_id TEXT NOT NULL, data TEXT NOT NULL,
  visit_date TEXT NOT NULL, start_time TEXT, end_time TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS run_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, run_id TEXT NOT NULL,
  seq INTEGER NOT NULL, type TEXT NOT NULL, ts TEXT NOT NULL, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_logs_session ON run_logs(session_id, id);
CREATE TABLE IF NOT EXISTS run_verdicts (
  run_id TEXT PRIMARY KEY, session_id TEXT NOT NULL, verdict TEXT NOT NULL,
  diagnosis TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS shares (
  slug TEXT PRIMARY KEY, plan_id TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reactions (
  course_id TEXT NOT NULL, device_id TEXT NOT NULL, kind TEXT NOT NULL,
  PRIMARY KEY(course_id, device_id, kind));
CREATE TABLE IF NOT EXISTS calendar_events (
  id TEXT PRIMARY KEY, plan_id TEXT, title TEXT NOT NULL, date TEXT NOT NULL,
  start_time TEXT NOT NULL, end_time TEXT NOT NULL, source TEXT NOT NULL);

"""

def get_conn() -> sqlite3.Connection:
    global _conn, _path
    with _lock:
        if _conn is None or _path != settings.db_path:
            if _conn is not None:
                _conn.close()
            if settings.db_path != ":memory:":
                Path(settings.db_path).parent.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(settings.db_path, check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _conn.executescript(SCHEMA)
            _conn.commit()
            _path = settings.db_path
        return _conn


@contextmanager
def tx():
    with _lock:
        conn = get_conn()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def dumps(o) -> str:
    return json.dumps(o, ensure_ascii=False)


def loads(s: str):
    return json.loads(s)
