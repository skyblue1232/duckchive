"""커뮤니티 데이터 내보내기: FastAPI SQLite → core-api(Spring) 가져오기용 JSON.

  # 운영 데이터 옮기기 (지금 DB 그대로)
  python scripts/export_community.py --db ./data/duckchive.sqlite3 --out dump.json
  # 시연용 시드 만들기 (빈 DB 에 시드를 넣고 뽑아 core-api 리소스로)
  python scripts/export_community.py --seed --out ../core-api/src/main/resources/seed/community-seed.json

core-api 는 회원이 하나도 없을 때 이 파일을 넣는다(CommunityBootstrap). 비밀번호 해시는 그대로 옮기고
(PBKDF2 → {pbkdf2-legacy}), 로그인 성공 시 BCrypt 로 바뀐다. 코스 본문은 옮기지 않는다 — AI 서버가 계속 가진다.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TABLES = {
    "users": "SELECT id, username, nickname, password_hash, salt, bio, created_at FROM users ORDER BY created_at, id",
    "posts": "SELECT * FROM posts ORDER BY id",
    "post_courses": "SELECT * FROM post_courses ORDER BY post_id, position",
    "post_likes": "SELECT * FROM post_likes",
    "post_saves": "SELECT * FROM post_saves",
    "challenge_joins": "SELECT * FROM challenge_joins",
    "comments": "SELECT * FROM comments ORDER BY id",
    "messages": "SELECT * FROM messages ORDER BY id",
    "saved_courses": "SELECT * FROM saved_courses",
}


def export(db_path: str) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    out: dict = {"exported_at": datetime.now(timezone.utc).isoformat(), "source": "fastapi-sqlite"}
    for name, sql in TABLES.items():
        out[name] = [dict(r) for r in conn.execute(sql)]
    conn.close()
    return out


def seeded_db() -> str:
    """임시 SQLite 에 FastAPI 시드(코스 + 커뮤니티)를 넣고 경로를 돌려준다."""
    path = os.path.join(tempfile.mkdtemp(), "seed.sqlite3")
    os.environ["DB_PATH"] = path
    from app.config import settings
    settings.db_path = path
    from app.domain import courses
    from app.community.seed import seed_community_if_empty
    courses.seed_if_empty()
    seed_community_if_empty()
    return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", help="내보낼 SQLite 경로 (기본: 설정의 DB_PATH)")
    ap.add_argument("--seed", action="store_true", help="빈 임시 DB 에 시드를 넣고 내보낸다")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.seed:
        db = seeded_db()
    else:
        from app.config import settings
        db = a.db or settings.db_path
    data = export(db)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    counts = {k: len(v) for k, v in data.items() if isinstance(v, list)}
    print(f"exported {db} -> {a.out}: {counts}")


if __name__ == "__main__":
    main()
