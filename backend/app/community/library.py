"""'코스 담기' 보관함.

- 담은 코스: saved_courses (어느 글에서 담았는지 source_post_id 로 연결)
- 커뮤니티 코스: 커뮤니티 글에 붙은 코스만 모아 보여 주는 목록 (여러 개 골라 한 번에 담기)
- 여러 개 골라 한 번에 빼기
"""
from __future__ import annotations

from ..db import loads, tx
from .posts import AGG_CTE, AGG_JOIN, AGG_SCORE, CommunityError, course_mini, now


def saved_courses(me: str) -> list[dict]:
    with tx() as c:
        rows = list(c.execute("""
            SELECT sc.course_id, sc.source_post_id, sc.created_at, co.data, p.title AS post_title
            FROM saved_courses sc JOIN courses co ON co.id = sc.course_id
            LEFT JOIN posts p ON p.id = sc.source_post_id
            WHERE sc.user_id=? ORDER BY sc.created_at DESC""", (me,)))
    return [{**course_mini(loads(r["data"])), "saved": True, "saved_at": r["created_at"],
             "source_post": {"id": r["source_post_id"], "title": r["post_title"]} if r["source_post_id"] else None}
            for r in rows]


def community_courses(me: str | None, q: str | None = None, sort: str = "popular", limit: int = 40) -> list[dict]:
    """커뮤니티 글에 첨부된 코스만. 같은 코스가 여러 글에 붙었으면 가장 점수 높은 글 기준."""
    order = "best_score DESC" if sort == "popular" else "last_post DESC"
    sql = f"""
    WITH {AGG_CTE},
    ps AS (SELECT p.id, {AGG_SCORE} AS score {AGG_JOIN})
    SELECT pc.course_id, co.data, MAX(ps.score) AS best_score, MAX(ps.id) AS last_post, COUNT(*) AS post_count,
           (SELECT ps2.id FROM ps ps2 JOIN post_courses pc2 ON pc2.post_id = ps2.id
             WHERE pc2.course_id = pc.course_id ORDER BY ps2.score DESC LIMIT 1) AS best_post_id,
           (SELECT COUNT(*) FROM saved_courses s WHERE s.course_id = pc.course_id) AS saved_count
    FROM post_courses pc JOIN ps ON ps.id = pc.post_id JOIN courses co ON co.id = pc.course_id
    GROUP BY pc.course_id ORDER BY {order} LIMIT :limit"""
    with tx() as c:
        rows = list(c.execute(sql, {"limit": max(1, min(limit, 100))}))
        mine = {r[0] for r in c.execute("SELECT course_id FROM saved_courses WHERE user_id=?", (me or "",))}
        titles = {r["id"]: r["title"] for r in c.execute(
            f"SELECT id, title FROM posts WHERE id IN ({','.join('?' * len(rows)) or 'NULL'})", [r["best_post_id"] for r in rows])}
    out = []
    for r in rows:
        mini = course_mini(loads(r["data"]))
        if q and q.lower() not in (mini["title"] + mini["artist"] + " ".join(mini["places"])).lower():
            continue
        out.append({**mini, "saved": r["course_id"] in mine, "post_count": r["post_count"],
                    "saved_count": r["saved_count"], "score": int(r["best_score"]),
                    "source_post": {"id": r["best_post_id"], "title": titles.get(r["best_post_id"])}})
    return out


def add_saved(me: str, course_ids: list[str], source_post_id: int | None = None) -> dict:
    ids = list(dict.fromkeys(course_ids))
    if not ids:
        raise CommunityError("담을 코스를 골라 주세요.")
    with tx() as c:
        marks = ",".join("?" * len(ids))
        found = {r[0] for r in c.execute(f"SELECT id FROM courses WHERE id IN ({marks})", ids)}
        if len(found) != len(ids):
            raise CommunityError("찾을 수 없는 코스가 있어요.", 404)
        if source_post_id is not None and not c.execute("SELECT 1 FROM posts WHERE id=?", (source_post_id,)).fetchone():
            source_post_id = None
        before = c.total_changes
        c.executemany("INSERT OR IGNORE INTO saved_courses(user_id,course_id,source_post_id,created_at) VALUES(?,?,?,?)",
                      [(me, cid, source_post_id, now()) for cid in ids])
        added = c.total_changes - before
    return {"added": added, "skipped": len(ids) - added, "courses": saved_courses(me)}


def remove_saved(me: str, course_ids: list[str]) -> dict:
    ids = list(dict.fromkeys(course_ids))
    if not ids:
        raise CommunityError("뺄 코스를 골라 주세요.")
    with tx() as c:
        marks = ",".join("?" * len(ids))
        removed = c.execute(f"DELETE FROM saved_courses WHERE user_id=? AND course_id IN ({marks})", (me, *ids)).rowcount
        # 글 단위 '담기' 표시는 그 글의 코스가 하나도 안 남으면 같이 풀어 준다
        c.execute("""DELETE FROM post_saves WHERE user_id=? AND post_id IN (SELECT pc.post_id FROM post_courses pc)
                     AND NOT EXISTS (SELECT 1 FROM saved_courses sc JOIN post_courses pc ON pc.course_id = sc.course_id
                                     WHERE sc.user_id = post_saves.user_id AND pc.post_id = post_saves.post_id)""", (me,))
    return {"removed": removed, "courses": saved_courses(me)}
