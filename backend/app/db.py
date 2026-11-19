"""SQLite 연결과 스키마.

- 계획·실행 로그·공유 카드·코스 반응 (Agent 플래너)
- 사용자·게시판·게시글·댓글·공감·담기·챌린지 참여·쪽지 (커뮤니티)

성능 설정(트러블슈팅 #1 참고): WAL + synchronous=NORMAL. 로깅 Agent가 이벤트마다 커밋해도
fsync 비용이 커지지 않게 한다. 자주 조회하는 외래키에는 인덱스를 둔다(트러블슈팅 #3).
"""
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
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, nickname TEXT NOT NULL,
  password_hash TEXT NOT NULL, salt TEXT NOT NULL, bio TEXT DEFAULT '', created_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS courses (
  id TEXT PRIMARY KEY, data TEXT NOT NULL, created_at TEXT NOT NULL, author_id TEXT REFERENCES users(id));
CREATE TABLE IF NOT EXISTS plans (
  id TEXT PRIMARY KEY, course_id TEXT NOT NULL, data TEXT NOT NULL,
  visit_date TEXT NOT NULL, start_time TEXT, end_time TEXT, created_at TEXT NOT NULL,
  user_id TEXT REFERENCES users(id));
CREATE TABLE IF NOT EXISTS run_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, run_id TEXT NOT NULL,
  seq INTEGER NOT NULL, type TEXT NOT NULL, ts TEXT NOT NULL, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_logs_session ON run_logs(session_id, id);
CREATE INDEX IF NOT EXISTS idx_logs_run ON run_logs(run_id, seq);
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

-- 커뮤니티 ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS saved_courses (
  user_id TEXT NOT NULL REFERENCES users(id), course_id TEXT NOT NULL REFERENCES courses(id),
  source_post_id INTEGER REFERENCES posts(id), created_at TEXT NOT NULL,
  PRIMARY KEY(user_id, course_id));
CREATE TABLE IF NOT EXISTS boards (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, post_type TEXT NOT NULL, description TEXT NOT NULL, sort INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS posts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, board_id TEXT NOT NULL REFERENCES boards(id),
  user_id TEXT NOT NULL REFERENCES users(id), type TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL,
  payload TEXT NOT NULL DEFAULT '{}', anonymous INTEGER NOT NULL DEFAULT 0, views INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_posts_board ON posts(board_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_posts_user ON posts(user_id);
CREATE INDEX IF NOT EXISTS idx_posts_created ON posts(created_at);
CREATE TABLE IF NOT EXISTS post_courses (
  post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE, course_id TEXT NOT NULL REFERENCES courses(id),
  position INTEGER NOT NULL, PRIMARY KEY(post_id, course_id));
CREATE TABLE IF NOT EXISTS post_likes (
  post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE, user_id TEXT NOT NULL REFERENCES users(id),
  created_at TEXT NOT NULL, PRIMARY KEY(post_id, user_id));
CREATE TABLE IF NOT EXISTS post_saves (
  post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE, user_id TEXT NOT NULL REFERENCES users(id),
  created_at TEXT NOT NULL, PRIMARY KEY(post_id, user_id));
CREATE TABLE IF NOT EXISTS challenge_joins (
  post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE, user_id TEXT NOT NULL REFERENCES users(id),
  status TEXT NOT NULL DEFAULT 'joined', created_at TEXT NOT NULL, PRIMARY KEY(post_id, user_id));
CREATE TABLE IF NOT EXISTS comments (
  id INTEGER PRIMARY KEY AUTOINCREMENT, post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL REFERENCES users(id), parent_id INTEGER REFERENCES comments(id),
  body TEXT NOT NULL, anonymous INTEGER NOT NULL DEFAULT 0, deleted INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id, id);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, sender_id TEXT NOT NULL REFERENCES users(id),
  receiver_id TEXT NOT NULL REFERENCES users(id), body TEXT NOT NULL, created_at TEXT NOT NULL, read_at TEXT);
CREATE INDEX IF NOT EXISTS idx_messages_pair ON messages(sender_id, receiver_id, id);
CREATE INDEX IF NOT EXISTS idx_messages_receiver ON messages(receiver_id, read_at);

-- 이동·장소 캐시 (외부 API 호출 수 절약) ------------------------------------
CREATE TABLE IF NOT EXISTS geo_cache (
  query TEXT PRIMARY KEY, name TEXT, address TEXT, lat REAL, lng REAL, source TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS route_cache (
  key TEXT PRIMARY KEY, data TEXT NOT NULL, source TEXT NOT NULL, created_at TEXT NOT NULL);
"""

# 이미 만들어진 DB 파일에 새 컬럼을 붙인다 (컬럼이 있으면 무시)
MIGRATIONS = [("plans", "user_id", "TEXT"), ("courses", "author_id", "TEXT")]


def _configure(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys=ON")
    if settings.db_path != ":memory:":
        conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")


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
            _configure(_conn)
            for table, col, typ in MIGRATIONS:
                try:
                    _conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")
                except sqlite3.OperationalError:
                    pass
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
