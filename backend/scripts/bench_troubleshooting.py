"""트러블슈팅 재현·측정 스크립트.

처음 만든 'v0(나이브)' 구현을 그대로 남겨 두고, 같은 데이터로 지금 구현과 시간을 비교한다.
    실행:  pnpm bench:api        (또는 cd backend && .venv/Scripts/python scripts/bench_troubleshooting.py)
    옵션:  --scale 0.2 (데이터 양 배율, 빠른 확인용)   --out ../docs/bench-result.md

#1 커뮤니티 피드 N+1          v0: 글마다 작성자·공감·댓글·담기·참여·내 상태·코스를 따로 조회
#2 랭킹 계산                  v0: 모든 글을 파이썬으로 가져와 카운트 후 정렬
#3 외래키 인덱스 누락          v0: comments.post_id / run_logs.run_id / messages.receiver_id 인덱스 없음
#4 로깅 Agent 이벤트별 커밋    v0: 기본 저널(DELETE) + synchronous=FULL 에서 이벤트마다 커밋
#5 쪽지함 목록                v0: 상대마다 마지막 쪽지·안 읽은 수를 따로 조회
#6 WebSocket 브로드캐스트      v0: 소켓마다 순서대로 await → 느린 소켓 하나가 전체를 막음
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import sqlite3
import statistics
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEMO_MODE", "true")

from app import db  # noqa: E402
from app.community import messages as msg_repo  # noqa: E402
from app.community import posts as post_repo  # noqa: E402
from app.community.posts import BOARDS  # noqa: E402
from app.community.realtime import Hub  # noqa: E402
from app.config import settings  # noqa: E402
from app.domain import courses  # noqa: E402


def timeit(fn, repeat=5, warmup=1):
    for _ in range(warmup):
        fn()
    ts = []
    for _ in range(repeat):
        t = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t) * 1000)
    return statistics.median(ts)


class QueryCounter:
    def __init__(self, conn):
        self.n = 0
        conn.set_trace_callback(self._cb)
        self.conn = conn

    def _cb(self, sql):
        if sql.lstrip().upper().startswith(("SELECT", "WITH")):
            self.n += 1

    def stop(self):
        self.conn.set_trace_callback(None)


# ---------------------------------------------------------------- 데이터 생성

def build_dataset(scale: float) -> dict:
    rnd = random.Random(42)
    n_users, n_posts = int(300 * scale) or 20, int(4000 * scale) or 100
    n_likes, n_comments, n_msgs = int(40000 * scale), int(60000 * scale), int(30000 * scale)
    now = datetime.now(timezone.utc)
    courses.seed_if_empty()
    post_repo.ensure_boards()
    with db.tx() as c:
        course_ids = [r[0] for r in c.execute("SELECT id FROM courses")]
        users = [f"bu{i}" for i in range(n_users)]
        c.executemany("INSERT INTO users(id,username,nickname,password_hash,salt,bio,created_at) VALUES(?,?,?,?,?,?,?)",
                      [(u, u, f"닉{i}", "x", "y", "", now.isoformat()) for i, u in enumerate(users)])
        posts = []
        for i in range(n_posts):
            b = rnd.choice(BOARDS)
            payload = {"goal": "정상 라면", "rules": ["a"], "difficulty": 2} if b["post_type"] == "challenge" else \
                {"work": "작품", "work_type": "drama", "work_type_label": "드라마", "place_name": "장소"} if b["post_type"] == "place" else {}
            ts = (now - timedelta(minutes=rnd.randint(0, 60 * 24 * 40))).isoformat()
            posts.append((b["id"], rnd.choice(users), b["post_type"], f"글 {i}", "본문 " * 30, json.dumps(payload),
                          int(rnd.random() < .15), rnd.randint(0, 500), ts, ts))
        c.executemany("""INSERT INTO posts(board_id,user_id,type,title,body,payload,anonymous,views,created_at,updated_at)
                         VALUES(?,?,?,?,?,?,?,?,?,?)""", posts)
        pids = [r[0] for r in c.execute("SELECT id FROM posts")]
        ptype = dict(c.execute("SELECT id, type FROM posts").fetchall())
        c.executemany("INSERT OR IGNORE INTO post_courses VALUES(?,?,?)",
                      [(p, rnd.choice(course_ids), 0) for p in pids if ptype[p] == "course" or rnd.random() < .2])
        c.executemany("INSERT OR IGNORE INTO post_likes VALUES(?,?,?)",
                      [(rnd.choice(pids), rnd.choice(users), now.isoformat()) for _ in range(n_likes)])
        c.executemany("INSERT OR IGNORE INTO post_saves VALUES(?,?,?)",
                      [(rnd.choice(pids), rnd.choice(users), now.isoformat()) for _ in range(n_likes // 4)])
        ch = [p for p in pids if ptype[p] == "challenge"]
        c.executemany("INSERT OR IGNORE INTO challenge_joins VALUES(?,?,?,?)",
                      [(rnd.choice(ch), rnd.choice(users), rnd.choice(["joined", "done"]), now.isoformat()) for _ in range(n_likes // 4)])
        c.executemany("INSERT INTO comments(post_id,user_id,parent_id,body,anonymous,deleted,created_at) VALUES(?,?,?,?,?,0,?)",
                      [(rnd.choice(pids), rnd.choice(users), None, "댓글", 1, now.isoformat()) for _ in range(n_comments)])
        me = users[0]
        peers = users[1:min(len(users), 120)]
        rows = []
        for i in range(n_msgs):
            other = rnd.choice(users[1:])
            s, r = (me, other) if (i % 3 == 0 and other in peers) else (other, me) if other in peers else (other, rnd.choice(users))
            if s == r:
                continue
            rows.append((s, r, "안녕", now.isoformat(), None if rnd.random() < .3 else now.isoformat()))
        c.executemany("INSERT INTO messages(sender_id,receiver_id,body,created_at,read_at) VALUES(?,?,?,?,?)", rows)
        c.executemany("INSERT INTO run_logs(session_id,run_id,seq,type,ts,payload) VALUES(?,?,?,?,?,?)",
                      [(f"s{i % 500}", f"r{i // 12}", i % 12, "tool.call", now.isoformat(), "{}") for i in range(int(120000 * scale))])
        c.execute("ANALYZE")
    return {"users": n_users, "posts": n_posts, "likes": n_likes, "comments": n_comments, "messages": len(rows),
            "run_logs": int(120000 * scale), "me": me}


# ---------------------------------------------------------------- v0 구현 (트러블슈팅 이전)

def v0_feed(me: str, limit: int = 20) -> list[dict]:
    """글 목록을 가져온 뒤 글마다 10개 안팎의 쿼리를 더 날린다 (N+1)."""
    c = db.get_conn()
    out = []
    for p in c.execute("SELECT * FROM posts ORDER BY id DESC LIMIT ?", (limit,)).fetchall():
        pid = p["id"]
        author = c.execute("SELECT nickname FROM users WHERE id=?", (p["user_id"],)).fetchone()
        cnt = lambda sql: c.execute(sql, (pid,)).fetchone()[0]  # noqa: E731
        likes = cnt("SELECT COUNT(*) FROM post_likes WHERE post_id=?")
        saves = cnt("SELECT COUNT(*) FROM post_saves WHERE post_id=?")
        comments = cnt("SELECT COUNT(*) FROM comments WHERE post_id=? AND deleted=0")
        joins = cnt("SELECT COUNT(*) FROM challenge_joins WHERE post_id=?")
        done = cnt("SELECT COUNT(*) FROM challenge_joins WHERE post_id=? AND status='done'")
        liked = c.execute("SELECT 1 FROM post_likes WHERE post_id=? AND user_id=?", (pid, me)).fetchone()
        saved = c.execute("SELECT 1 FROM post_saves WHERE post_id=? AND user_id=?", (pid, me)).fetchone()
        joined = c.execute("SELECT status FROM challenge_joins WHERE post_id=? AND user_id=?", (pid, me)).fetchone()
        cs = []
        for r in c.execute("SELECT course_id FROM post_courses WHERE post_id=?", (pid,)).fetchall():
            row = c.execute("SELECT data FROM courses WHERE id=?", (r[0],)).fetchone()
            cs.append(post_repo.course_mini(json.loads(row["data"])))
        out.append({"id": pid, "author": author["nickname"], "score": likes * 3 + saves * 4 + comments * 2 + joins * 3 + done * 5 + p["views"] // 10,
                    "liked": bool(liked), "saved": bool(saved), "joined": joined[0] if joined else None, "courses": cs})
    return out


def v0_ranking(me: str, limit: int = 20) -> list[dict]:
    """모든 글을 파이썬으로 가져와 하나씩 점수를 계산하고 정렬."""
    c = db.get_conn()
    scored = []
    for p in c.execute("SELECT * FROM posts").fetchall():
        pid = p["id"]
        cnt = lambda sql: c.execute(sql, (pid,)).fetchone()[0]  # noqa: E731
        s = (cnt("SELECT COUNT(*) FROM post_likes WHERE post_id=?") * 3 + cnt("SELECT COUNT(*) FROM post_saves WHERE post_id=?") * 4
             + cnt("SELECT COUNT(*) FROM comments WHERE post_id=? AND deleted=0") * 2
             + cnt("SELECT COUNT(*) FROM challenge_joins WHERE post_id=?") * 3
             + cnt("SELECT COUNT(*) FROM challenge_joins WHERE post_id=? AND status='done'") * 5 + p["views"] // 10)
        scored.append((s, pid))
    scored.sort(reverse=True)
    return scored[:limit]


def v0_threads(me: str) -> list[dict]:
    c = db.get_conn()
    peers = [r[0] for r in c.execute("""SELECT DISTINCT CASE WHEN sender_id=? THEN receiver_id ELSE sender_id END
                                        FROM messages WHERE sender_id=? OR receiver_id=?""", (me, me, me))]
    out = []
    for peer in peers:
        last = c.execute("""SELECT * FROM messages WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)
                            ORDER BY id DESC LIMIT 1""", (me, peer, peer, me)).fetchone()
        unread = c.execute("SELECT COUNT(*) FROM messages WHERE receiver_id=? AND sender_id=? AND read_at IS NULL", (me, peer)).fetchone()[0]
        nick = c.execute("SELECT nickname FROM users WHERE id=?", (peer,)).fetchone()[0]
        out.append({"peer": peer, "nickname": nick, "last": last["id"], "unread": unread})
    out.sort(key=lambda x: -x["last"])
    return out


# ---------------------------------------------------------------- 측정

def bench_queries(scale: float) -> tuple[dict, list[dict]]:
    tmp = tempfile.mkdtemp()
    settings.db_path = str(Path(tmp) / "bench.sqlite3")
    t = time.perf_counter()
    info = build_dataset(scale)
    info["build_s"] = round(time.perf_counter() - t, 1)
    me = info["me"]
    conn = db.get_conn()
    rows = []
    IDX = {
        "idx_comments_post": ("CREATE INDEX idx_comments_post ON comments(post_id, id)",
                              "SELECT * FROM comments WHERE post_id=1 ORDER BY id"),
        "idx_logs_run": ("CREATE INDEX idx_logs_run ON run_logs(run_id, seq)",
                         "SELECT * FROM run_logs WHERE run_id='r1' ORDER BY seq"),
        "idx_messages_receiver": ("CREATE INDEX idx_messages_receiver ON messages(receiver_id, read_at)",
                                  "SELECT COUNT(*) FROM messages WHERE receiver_id='bu1' AND read_at IS NULL"),
    }

    def set_indexes(on: bool):
        for name, (create, _) in IDX.items():
            conn.execute(f"DROP INDEX IF EXISTS {name}")
            if on:
                conn.execute(create)
        conn.execute("ANALYZE")
        conn.commit()

    def count(fn):
        qc = QueryCounter(conn)
        fn()
        n = qc.n
        qc.stop()
        return n

    # 쿼리 구조 개선(#1 #2 #5): v0 = 처음 구현(N+1, 인덱스 없음) / 현재 = 집계 쿼리 + 인덱스
    cases = [
        ("#1 커뮤니티 피드 20개 (N+1)", lambda: v0_feed(me), lambda: post_repo.list_posts(me, limit=20),
         "글마다 작성자·카운트·내 상태·코스 개별 조회 → 상관 서브쿼리 1회 + 코스 IN 일괄 조회"),
        ("#2 점수 랭킹 Top 20", lambda: v0_ranking(me), lambda: post_repo.ranking_posts(me, "all", None, 20),
         "모든 글을 파이썬 루프로 집계·정렬 → SQL 한 번으로 점수 계산·ORDER BY"),
        ("#5 쪽지함 목록", lambda: v0_threads(me), lambda: msg_repo.threads(me),
         "상대마다 마지막 쪽지·안 읽은 수 개별 조회 → UNION ALL + GROUP BY 한 번"),
    ]
    set_indexes(False)
    before = {name: (timeit(b), count(b)) for name, b, _, _ in cases}
    set_indexes(True)
    for name, _, af, note in cases:
        t_after, q_after = timeit(af), count(af)
        t_before, q_before = before[name]
        rows.append({"case": name, "before_ms": round(t_before, 2), "after_ms": round(t_after, 2),
                     "speedup": round(t_before / t_after, 1), "queries_before": q_before, "queries_after": q_after, "note": note})

    # 인덱스 단독 효과(#3): 같은 쿼리를 인덱스 없이/있게
    idx_cases = [
        ("comments(post_id)", "idx_comments_post",
         lambda: [conn.execute("SELECT * FROM comments WHERE post_id=? ORDER BY id", (pid,)).fetchall() for pid in range(1, 201)],
         "글 상세 200회의 댓글 조회"),
        ("run_logs(run_id)", "idx_logs_run",
         lambda: [conn.execute("SELECT * FROM run_logs WHERE run_id=? ORDER BY seq", (f"r{i}",)).fetchall() for i in range(200)],
         "로깅 Agent 실행 단위 판정 200회"),
        ("messages(receiver_id, read_at)", "idx_messages_receiver",
         lambda: [conn.execute("SELECT COUNT(*) FROM messages WHERE receiver_id=? AND read_at IS NULL", (f"bu{i}",)).fetchone() for i in range(200)],
         "안 읽은 쪽지 수 200회 (WebSocket 접속마다)"),
    ]
    for label, idx, fn, note in idx_cases:
        create, probe = IDX[idx]
        conn.execute(f"DROP INDEX IF EXISTS {idx}")
        plan_b = conn.execute("EXPLAIN QUERY PLAN " + probe).fetchall()[0][-1]
        b = timeit(fn, repeat=3)
        conn.execute(create)
        conn.execute("ANALYZE")
        plan_a = conn.execute("EXPLAIN QUERY PLAN " + probe).fetchall()[0][-1]
        a = timeit(fn, repeat=3)
        rows.append({"case": f"#3 인덱스 {label}", "before_ms": round(b, 2), "after_ms": round(a, 2), "speedup": round(b / a, 1),
                     "queries_before": 200, "queries_after": 200, "note": f"{note} · `{plan_b}` → `{plan_a}`"})
    conn.commit()
    return info, rows


def bench_logging(n_events: int) -> dict:
    """로깅 Agent가 이벤트마다 INSERT+COMMIT 하는 패턴 (Agent 1회 실행 ≈ 12~20 이벤트)."""
    def run(journal: str, sync: str) -> float:
        d = tempfile.mkdtemp()
        c = sqlite3.connect(str(Path(d) / "log.sqlite3"))
        c.execute(f"PRAGMA journal_mode={journal}")
        c.execute(f"PRAGMA synchronous={sync}")
        c.execute("CREATE TABLE run_logs(id INTEGER PRIMARY KEY, session_id, run_id, seq, type, ts, payload)")
        t = time.perf_counter()
        for i in range(n_events):
            c.execute("INSERT INTO run_logs(session_id,run_id,seq,type,ts,payload) VALUES(?,?,?,?,?,?)",
                      ("s", f"r{i // 15}", i % 15, "tool.call", "t", json.dumps({"tool": "kopis", "args": {"i": i}})))
            c.commit()
        dt = (time.perf_counter() - t) * 1000
        c.close()
        return dt
    before = statistics.median(run("DELETE", "FULL") for _ in range(3))
    after = statistics.median(run("WAL", "NORMAL") for _ in range(3))
    return {"case": f"#4 로깅 Agent 이벤트 {n_events}개 저장", "before_ms": round(before, 1), "after_ms": round(after, 1),
            "speedup": round(before / after, 1), "per_event_before_ms": round(before / n_events, 3),
            "per_event_after_ms": round(after / n_events, 3),
            "note": "기본 저널(DELETE)+FULL: 커밋마다 fsync 2~3회 → WAL+NORMAL: 커밋은 WAL append, fsync는 체크포인트 때"}


def bench_ws(n_sockets: int, slow_ms: int) -> dict:
    class Sock:
        def __init__(self, delay):
            self.delay, self.at = delay, None

        async def send_json(self, ev):
            await asyncio.sleep(self.delay)
            self.at = time.perf_counter()

    async def sequential(socks, ev):
        for s in socks:
            await s.send_json(ev)

    async def go(mode):
        socks = [Sock(slow_ms / 1000 if i == 0 else 0) for i in range(n_sockets)]   # 첫 소켓만 느린 모바일 회선
        hub = Hub()
        for s in socks:
            hub.add("room", s)
        t = time.perf_counter()
        if mode == "before":
            await sequential(socks, {"type": "comment:new"})
        else:
            await hub.to_user("room", {"type": "comment:new"})
        fast = [s.at - t for s in socks[1:]]
        return max(fast) * 1000
    before = asyncio.run(go("before"))
    after = asyncio.run(go("after"))
    return {"case": f"#6 WebSocket {n_sockets}명 브로드캐스트 (느린 소켓 1개 {slow_ms}ms)", "before_ms": round(before, 1),
            "after_ms": round(after, 1), "speedup": round(before / after, 1),
            "note": "순차 await → asyncio.gather 동시 전송 + 실패 소켓 정리. 값은 '정상 소켓이 받기까지 걸린 최대 시간'"}


def render(info, rows) -> str:
    lines = ["| 사례 | 개선 전 | 개선 후 | 배율 | 쿼리 수 (전→후) | 내용 |", "|---|---:|---:|---:|---:|---|"]
    for r in rows:
        q = f"{r['queries_before']}→{r['queries_after']}" if "queries_before" in r else "-"
        lines.append(f"| {r['case']} | {r['before_ms']} ms | {r['after_ms']} ms | ×{r['speedup']} | {q} | {r['note']} |")
    head = (f"측정 환경: Python {sys.version.split()[0]}, SQLite {sqlite3.sqlite_version}, {sys.platform} · "
            f"데이터: 회원 {info['users']}, 글 {info['posts']}, 공감 {info['likes']}, 댓글 {info['comments']}, "
            f"쪽지 {info['messages']}, 실행 로그 {info['run_logs']} · 중앙값(5회)")
    return head + "\n\n" + "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    info, rows = bench_queries(a.scale)
    rows.append(bench_logging(int(600 * max(a.scale, 0.2))))
    rows.append(bench_ws(200, 300))
    md = render(info, rows)
    print(md)
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps({"info": info, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
