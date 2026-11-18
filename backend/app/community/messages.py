"""쪽지(1:1 메시지).

대화방 목록은 '상대별 마지막 쪽지 + 안 읽은 수' 를 한 번의 쿼리로 만든다 (트러블슈팅 #4).
"""
from __future__ import annotations

from ..db import tx
from .posts import CommunityError, now

THREADS_SQL = """
WITH mine AS (
  SELECT id, receiver_id AS peer FROM messages WHERE sender_id = :me
  UNION ALL
  SELECT id, sender_id AS peer FROM messages WHERE receiver_id = :me
), last AS (SELECT peer, MAX(id) AS mid FROM mine GROUP BY peer)
SELECT last.peer, u.nickname, m.id, m.sender_id, m.body, m.created_at,
  (SELECT COUNT(*) FROM messages x WHERE x.receiver_id = :me AND x.sender_id = last.peer AND x.read_at IS NULL) AS unread
FROM last JOIN messages m ON m.id = last.mid JOIN users u ON u.id = last.peer
ORDER BY m.id DESC
"""


def _msg(r, me: str) -> dict:
    return {"id": r["id"], "sender_id": r["sender_id"], "receiver_id": r["receiver_id"], "body": r["body"],
            "created_at": r["created_at"], "read_at": r["read_at"], "mine": r["sender_id"] == me}


def send(me: str, to: str, body: str) -> dict:
    body = body.strip()
    if not body:
        raise CommunityError("쪽지 내용을 적어 주세요.")
    if to == me:
        raise CommunityError("나에게는 쪽지를 보낼 수 없어요.")
    with tx() as c:
        if not c.execute("SELECT 1 FROM users WHERE id=?", (to,)).fetchone():
            raise CommunityError("받는 사람을 찾을 수 없어요.", 404)
        cur = c.execute("INSERT INTO messages(sender_id,receiver_id,body,created_at) VALUES(?,?,?,?)",
                        (me, to, body[:500], now()))
        row = c.execute("SELECT * FROM messages WHERE id=?", (cur.lastrowid,)).fetchone()
    return _msg(row, me)


def threads(me: str, online=lambda _uid: False) -> list[dict]:
    with tx() as c:
        rows = list(c.execute(THREADS_SQL, {"me": me}))
    return [{"peer": {"id": r["peer"], "nickname": r["nickname"], "online": online(r["peer"])},
             "last": {"id": r["id"], "body": r["body"], "created_at": r["created_at"], "mine": r["sender_id"] == me},
             "unread": r["unread"]} for r in rows]


def thread(me: str, peer: str, before: int | None = None, limit: int = 40) -> dict:
    """최근 쪽지부터 limit 개(오래된 순으로 정렬해 반환). 열면 상대가 보낸 쪽지를 읽음 처리한다."""
    limit = max(1, min(limit, 100))
    with tx() as c:
        u = c.execute("SELECT id, nickname FROM users WHERE id=?", (peer,)).fetchone()
        if not u:
            raise CommunityError("상대를 찾을 수 없어요.", 404)
        cond = "AND id < :before" if before else ""
        rows = list(c.execute(f"""
            SELECT * FROM (
              SELECT * FROM messages WHERE sender_id=:me AND receiver_id=:peer {cond}
              UNION ALL
              SELECT * FROM messages WHERE sender_id=:peer AND receiver_id=:me {cond}
            ) ORDER BY id DESC LIMIT :limit""", {"me": me, "peer": peer, "before": before or 0, "limit": limit + 1}))
        read = c.execute("UPDATE messages SET read_at=? WHERE receiver_id=? AND sender_id=? AND read_at IS NULL",
                         (now(), me, peer)).rowcount
    more = len(rows) > limit
    rows = rows[:limit][::-1]
    return {"peer": {"id": u["id"], "nickname": u["nickname"]}, "messages": [_msg(r, me) for r in rows],
            "has_more": more, "marked_read": read}


def mark_read(me: str, peer: str) -> int:
    with tx() as c:
        return c.execute("UPDATE messages SET read_at=? WHERE receiver_id=? AND sender_id=? AND read_at IS NULL",
                         (now(), me, peer)).rowcount


def unread_count(me: str) -> int:
    with tx() as c:
        return c.execute("SELECT COUNT(*) FROM messages WHERE receiver_id=? AND read_at IS NULL", (me,)).fetchone()[0]
