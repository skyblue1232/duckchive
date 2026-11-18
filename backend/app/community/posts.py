"""게시판·게시글·댓글·공감·담기·챌린지 참여·랭킹.

게시판은 덕질 대분류(코스·투어·챌린지·덕꾸)를 따르고, 글 type 마다 요약 박스(payload)가 다르다.
  course    코스   : 첨부 코스(post_courses) 1~5개 → 코스 미니 박스(장소 흐름)
  place     투어   : tour_type(생카·성지·촬영지·팝업)·work·scene·place_name·address·tip → 장소/장면 박스
  challenge 챌린지 : goal·duration(당일~장기)·duration_label·place·rules·difficulty·period·reward → 챌린지 박스
  dukku     덕꾸   : kind(최애 조합·손민수·꾸미기)·target·source·items·tip → 덕꾸 박스(재료/아이템 목록)
  free      자유   : 요약 박스 없음(코스를 붙이면 코스 박스)

목록 조회는 '한 번의 SQL + 코스 일괄 조회' 로 끝난다 (트러블슈팅 #1: N+1 제거).
점수 = 공감×3 + 담기×4 + 댓글×2 + 챌린지 참여×3 + 챌린지 완료×5 + 조회÷10
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..db import dumps, loads, tx
from ..domain import categories as cats

BOARDS = [
    {"id": "course", "name": "코스", "post_type": "course", "icon": "pin", "tone": "yellow",
     "description": "공연 날 동선·하루 코스·덕질 여행을 자랑하고 담아 가요", "sort": 1},
    {"id": "tour", "name": "투어", "post_type": "place", "icon": "film", "tone": "pink",
     "description": "생카·성지순례·촬영지·팝업, 그 장소를 나눠요", "sort": 2},
    {"id": "challenge", "name": "챌린지", "post_type": "challenge", "icon": "mountain", "tone": "mint",
     "description": "당일부터 몇 달·몇 년짜리까지, 덕질 챌린지에 도전해요", "sort": 3},
    {"id": "dukku", "name": "덕꾸", "post_type": "dukku", "icon": "heart", "tone": "coral",
     "description": "최애 조합 만들어 먹기·손민수·굿즈 꾸미기", "sort": 4},
    {"id": "free", "name": "자유", "post_type": "free", "icon": "chat", "tone": "lavender",
     "description": "덕질 수다·질문·정보", "sort": 5},
]
LEGACY_BOARDS = {"pilgrim": "tour"}   # 예전 게시판 id → 새 id
BOARD_BY_ID = {b["id"]: b for b in BOARDS}
WORK_TYPES = {"drama": "드라마", "movie": "영화", "mv": "뮤비", "variety": "예능", "etc": "기타"}
TOUR_TYPES = cats.TAXONOMY["tour"]["subs"]
DURATIONS = cats.TAXONOMY["challenge"]["subs"]
DUKKU_KINDS = cats.TAXONOMY["dukku"]["subs"]
HOT_SCORE = 40
EXCERPT = 90

SCORE_SQL = "(likes*3 + saves*4 + comments*2 + joins*3 + done*5 + views/10)"

# 한 번의 쿼리로 목록에 필요한 카운트·내 상태를 모두 가져온다. 각 서브쿼리는 (post_id, ...) 인덱스를 탄다.
POST_SELECT = """
SELECT * , {score} AS score FROM (
  SELECT p.*, u.nickname AS author_nickname,
    (SELECT COUNT(*) FROM post_likes l WHERE l.post_id = p.id) AS likes,
    (SELECT COUNT(*) FROM post_saves s WHERE s.post_id = p.id) AS saves,
    (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id AND c.deleted = 0) AS comments,
    (SELECT COUNT(*) FROM challenge_joins j WHERE j.post_id = p.id) AS joins,
    (SELECT COUNT(*) FROM challenge_joins j WHERE j.post_id = p.id AND j.status = 'done') AS done,
    EXISTS(SELECT 1 FROM post_likes l WHERE l.post_id = p.id AND l.user_id = :me) AS me_liked,
    EXISTS(SELECT 1 FROM post_saves s WHERE s.post_id = p.id AND s.user_id = :me) AS me_saved,
    (SELECT status FROM challenge_joins j WHERE j.post_id = p.id AND j.user_id = :me) AS me_joined
  FROM posts p JOIN users u ON u.id = p.user_id
  {where}
) {outer}
""".replace("{score}", SCORE_SQL)


class CommunityError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_boards() -> None:
    """게시판 upsert + 예전 게시판(pilgrim 등)의 글을 새 게시판으로 옮기고 지운다."""
    with tx() as c:
        for b in BOARDS:
            c.execute("""INSERT INTO boards(id,name,post_type,description,sort) VALUES(?,?,?,?,?)
                         ON CONFLICT(id) DO UPDATE SET name=excluded.name, post_type=excluded.post_type,
                         description=excluded.description, sort=excluded.sort""",
                      (b["id"], b["name"], b["post_type"], b["description"], b["sort"]))
        for old, new in LEGACY_BOARDS.items():
            c.execute("UPDATE posts SET board_id=? WHERE board_id=?", (new, old))
            c.execute("DELETE FROM boards WHERE id=?", (old,))


# ---- 코스 미니 박스 --------------------------------------------------------

def course_mini(data: dict) -> dict:
    data = cats.normalize(data)
    ms = data.get("missions", [])
    places = []
    for m in ms:
        if m.get("place_name") and m["place_name"] not in places:
            places.append(m["place_name"])
    return {"id": data["id"], "title": data["title"], "category": data.get("category"),
            "category_label": data.get("category_label"), "subcategory": data.get("subcategory"),
            "subcategory_label": data.get("subcategory_label"), "duration_label": data.get("duration_label") or "",
            "artist": data.get("artist", ""),
            "mission_count": len(ms), "places": places[:4], "place_count": len(places),
            "total_min": sum(int(m.get("dwell_min") or 0) for m in ms),
            "creator": (data.get("creator") or {}).get("name", ""), "sample": bool(data.get("sample"))}


def _courses_for(c, post_ids: list[int]) -> dict[int, list[dict]]:
    if not post_ids:
        return {}
    marks = ",".join("?" * len(post_ids))
    out: dict[int, list[dict]] = {pid: [] for pid in post_ids}
    for r in c.execute(f"""SELECT pc.post_id, co.data FROM post_courses pc JOIN courses co ON co.id = pc.course_id
                           WHERE pc.post_id IN ({marks}) ORDER BY pc.post_id, pc.position""", post_ids):
        out[r["post_id"]].append(course_mini(loads(r["data"])))
    return out


def _saved_course_ids(c, uid: str | None) -> set[str]:
    if not uid:
        return set()
    return {r[0] for r in c.execute("SELECT course_id FROM saved_courses WHERE user_id=?", (uid,))}


# ---- 출력 형태 ----------------------------------------------------------------

def _author(row, me: str | None) -> dict:
    mine = row["user_id"] == me
    if row["anonymous"]:
        return {"id": None, "nickname": "익명", "anonymous": True, "is_me": mine}
    return {"id": row["user_id"], "nickname": row["author_nickname"], "anonymous": False, "is_me": mine}


def _out(row, me: str | None, courses: list[dict], saved_ids: set[str], full: bool = False) -> dict:
    body = row["body"]
    b = BOARD_BY_ID.get(row["board_id"], {})
    counts = {k: row[k] for k in ("likes", "saves", "comments", "joins", "done")}
    return {
        "id": row["id"], "board_id": row["board_id"], "board_name": b.get("name", ""), "type": row["type"],
        "title": row["title"], "body": body if full else (body[:EXCERPT] + ("…" if len(body) > EXCERPT else "")),
        "payload": loads(row["payload"]), "author": _author(row, me), "created_at": row["created_at"],
        "updated_at": row["updated_at"], "views": row["views"], "counts": counts, "score": int(row["score"]),
        "hot": int(row["score"]) >= HOT_SCORE,
        "me": {"liked": bool(row["me_liked"]), "saved": bool(row["me_saved"]), "joined": row["me_joined"]},
        "courses": [{**co, "saved": co["id"] in saved_ids} for co in courses],
    }


def _query(c, me: str | None, where: str = "", params: dict | None = None, outer: str = "") -> list:
    return list(c.execute(POST_SELECT.format(where=where, outer=outer), {"me": me or "", **(params or {})}))


def _render(c, rows, me: str | None, full: bool = False) -> list[dict]:
    courses = _courses_for(c, [r["id"] for r in rows])
    saved = _saved_course_ids(c, me)
    return [_out(r, me, courses.get(r["id"], []), saved, full) for r in rows]


# ---- 게시판 / 목록 ------------------------------------------------------------

def boards_overview(me: str | None) -> list[dict]:
    """게시판 목록 + 각 게시판 최신 글 제목 2개 (에타 메인처럼)."""
    out = []
    with tx() as c:
        for b in BOARDS:
            latest = [dict(id=r["id"], title=r["title"], created_at=r["created_at"]) for r in c.execute(
                "SELECT id, title, created_at FROM posts WHERE board_id=? ORDER BY id DESC LIMIT 2", (b["id"],))]
            total = c.execute("SELECT COUNT(*) FROM posts WHERE board_id=?", (b["id"],)).fetchone()[0]
            out.append({**b, "latest": latest, "total": total})
    return out


def list_posts(me: str | None, board: str | None = None, sort: str = "latest", q: str | None = None,
               author: str | None = None, before: int | None = None, limit: int = 20,
               hot: bool = False, offset: int = 0) -> dict:
    limit = max(1, min(limit, 50))
    conds, params = [], {}
    if board:
        board = LEGACY_BOARDS.get(board, board)
        if board not in BOARD_BY_ID:
            raise CommunityError("없는 게시판이에요.", 404)
        conds.append("p.board_id = :board"); params["board"] = board
    if q:
        conds.append("(p.title LIKE :q OR p.body LIKE :q)"); params["q"] = f"%{q.strip()}%"
    if author:
        conds.append("p.user_id = :author AND (p.anonymous = 0 OR p.user_id = :me)"); params["author"] = author
    if sort == "latest" and before:
        conds.append("p.id < :before"); params["before"] = before
    where = ("WHERE " + " AND ".join(conds)) if conds else ""
    outer = ""
    if hot:
        outer = f"WHERE {SCORE_SQL} >= {HOT_SCORE} "
    if sort == "popular":
        outer += "ORDER BY score DESC, id DESC LIMIT :limit OFFSET :offset"
    else:
        outer += "ORDER BY id DESC LIMIT :limit"
    params.update(limit=limit + 1, offset=offset)
    with tx() as c:
        rows = _query(c, me, where, params, outer)
        more = len(rows) > limit
        rows = rows[:limit]
        posts = _render(c, rows, me)
    nxt = None
    if more:
        nxt = {"before": posts[-1]["id"]} if sort == "latest" else {"offset": offset + limit}
    return {"posts": posts, "next": nxt}


def get_post(post_id: int, me: str | None, count_view: bool = True) -> dict:
    with tx() as c:
        owner = c.execute("SELECT user_id FROM posts WHERE id=?", (post_id,)).fetchone()
        if not owner:
            raise CommunityError("글을 찾을 수 없어요. 삭제되었을 수 있어요.", 404)
        if count_view and owner["user_id"] != me:
            c.execute("UPDATE posts SET views = views + 1 WHERE id=?", (post_id,))
        rows = _query(c, me, "WHERE p.id = :pid", {"pid": post_id})
        post = _render(c, rows, me, full=True)[0]
        if post["type"] == "challenge":
            post["participants"] = [
                {"nickname": r["nickname"], "status": r["status"]} for r in c.execute(
                    """SELECT u.nickname, j.status FROM challenge_joins j JOIN users u ON u.id = j.user_id
                       WHERE j.post_id=? ORDER BY j.status = 'done' DESC, j.created_at LIMIT 12""", (post_id,))]
    return post


# ---- 작성 / 수정 / 삭제 --------------------------------------------------------

def _clean_payload(ptype: str, payload: dict | None) -> dict:
    p = payload or {}
    s = lambda k, n=60: str(p.get(k) or "").strip()[:n]  # noqa: E731
    if ptype == "challenge":
        if not s("goal"):
            raise CommunityError("챌린지 목표를 적어 주세요. 예: 정상 가서 라면 먹기")
        rules = [str(r).strip()[:40] for r in (p.get("rules") or []) if str(r).strip()][:5]
        try:
            diff = min(3, max(1, int(p.get("difficulty") or 1)))
        except (TypeError, ValueError):
            diff = 1
        dur = p.get("duration") if p.get("duration") in DURATIONS else "day"
        return {"goal": s("goal"), "duration": dur, "duration_kind_label": DURATIONS[dur],
                "duration_label": s("duration_label", 20) or DURATIONS[dur], "place": s("place"), "rules": rules,
                "difficulty": diff, "period": s("period", 30), "reward": s("reward", 40)}
    if ptype == "place":
        tt = p.get("tour_type") if p.get("tour_type") in TOUR_TYPES else ("sungji" if s("work") else "saengka")
        if not s("place_name"):
            raise CommunityError("장소 이름을 적어 주세요.")
        if tt in ("sungji", "filming") and not s("work"):
            raise CommunityError("성지순례·촬영지는 작품(뮤비·드라마·영화) 이름을 적어 주세요.")
        wt = p.get("work_type") if p.get("work_type") in WORK_TYPES else "etc"
        out = {"tour_type": tt, "tour_type_label": TOUR_TYPES[tt], "work": s("work"), "work_type": wt,
               "work_type_label": WORK_TYPES[wt] if s("work") else "", "scene": s("scene", 80),
               "place_name": s("place_name"), "address": s("address", 80), "tip": s("tip", 80)}
        for k in ("lat", "lng"):
            if isinstance(p.get(k), (int, float)):
                out[k] = float(p[k])
        return out
    if ptype == "dukku":
        kind = p.get("kind") if p.get("kind") in DUKKU_KINDS else "combo"
        if not s("target"):
            raise CommunityError("무엇을 따라 했는지 적어 주세요. 예: 불닭 들기름 막국수")
        items = [str(i).strip()[:30] for i in (p.get("items") or []) if str(i).strip()][:8]
        return {"kind": kind, "kind_label": DUKKU_KINDS[kind], "target": s("target"), "source": s("source", 80),
                "items": items, "tip": s("tip", 80)}
    return {}


def _set_courses(c, post_id: int, course_ids: list[str]) -> None:
    ids = list(dict.fromkeys(course_ids))[:5]
    if ids:
        marks = ",".join("?" * len(ids))
        found = {r[0] for r in c.execute(f"SELECT id FROM courses WHERE id IN ({marks})", ids)}
        missing = [i for i in ids if i not in found]
        if missing:
            raise CommunityError("첨부한 코스 중 찾을 수 없는 코스가 있어요.", 404)
    c.execute("DELETE FROM post_courses WHERE post_id=?", (post_id,))
    c.executemany("INSERT INTO post_courses(post_id,course_id,position) VALUES(?,?,?)",
                  [(post_id, cid, i) for i, cid in enumerate(ids)])


def create_post(me: str, board_id: str, title: str, body: str, payload: dict | None,
                course_ids: list[str] | None, anonymous: bool) -> dict:
    board_id = LEGACY_BOARDS.get(board_id, board_id)
    b = BOARD_BY_ID.get(board_id)
    if not b:
        raise CommunityError("없는 게시판이에요.", 404)
    ptype = b["post_type"]
    if ptype == "course" and not course_ids:
        raise CommunityError("자랑할 코스를 하나 이상 붙여 주세요.")
    clean = _clean_payload(ptype, payload)
    ts = now()
    with tx() as c:
        cur = c.execute("""INSERT INTO posts(board_id,user_id,type,title,body,payload,anonymous,views,created_at,updated_at)
                           VALUES(?,?,?,?,?,?,?,0,?,?)""",
                        (board_id, me, ptype, title.strip(), body.strip(), dumps(clean), int(anonymous), ts, ts))
        pid = cur.lastrowid
        _set_courses(c, pid, course_ids or [])
    return get_post(pid, me, count_view=False)


def _own(c, post_id: int, me: str):
    row = c.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
    if not row:
        raise CommunityError("글을 찾을 수 없어요.", 404)
    if row["user_id"] != me:
        raise CommunityError("내가 쓴 글만 고칠 수 있어요.", 403)
    return row


def update_post(post_id: int, me: str, patch: dict) -> dict:
    with tx() as c:
        row = _own(c, post_id, me)
        sets, vals = [], []
        for k in ("title", "body"):
            if patch.get(k) is not None:
                sets.append(f"{k}=?"); vals.append(patch[k].strip())
        if patch.get("payload") is not None:
            sets.append("payload=?"); vals.append(dumps(_clean_payload(row["type"], patch["payload"])))
        if patch.get("course_ids") is not None:
            if row["type"] == "course" and not patch["course_ids"]:
                raise CommunityError("자랑할 코스를 하나 이상 붙여 주세요.")
            _set_courses(c, post_id, patch["course_ids"])
        sets.append("updated_at=?"); vals.append(now())
        c.execute(f"UPDATE posts SET {', '.join(sets)} WHERE id=?", (*vals, post_id))
    return get_post(post_id, me, count_view=False)


def delete_post(post_id: int, me: str) -> None:
    with tx() as c:
        _own(c, post_id, me)
        c.execute("DELETE FROM posts WHERE id=?", (post_id,))   # 댓글·공감 등은 ON DELETE CASCADE
        c.execute("UPDATE saved_courses SET source_post_id = NULL WHERE source_post_id=?", (post_id,))


# ---- 반응 -----------------------------------------------------------------------

def _post_owner(c, post_id: int) -> dict:
    row = c.execute("SELECT id, user_id, title, type FROM posts WHERE id=?", (post_id,)).fetchone()
    if not row:
        raise CommunityError("글을 찾을 수 없어요.", 404)
    return dict(row)


def toggle_like(post_id: int, me: str) -> tuple[dict, bool, dict]:
    """반환: (갱신된 글, 이번에 공감했는지, 글 정보)"""
    with tx() as c:
        info = _post_owner(c, post_id)
        if c.execute("DELETE FROM post_likes WHERE post_id=? AND user_id=?", (post_id, me)).rowcount:
            liked = False
        else:
            c.execute("INSERT INTO post_likes(post_id,user_id,created_at) VALUES(?,?,?)", (post_id, me, now()))
            liked = True
    return get_post(post_id, me, count_view=False), liked, info


def toggle_save(post_id: int, me: str) -> dict:
    """글 담기. 코스가 붙은 글이면 그 코스들을 '내가 담은 코스'에도 넣는다(빼면 같이 뺀다)."""
    with tx() as c:
        _post_owner(c, post_id)
        cids = [r[0] for r in c.execute("SELECT course_id FROM post_courses WHERE post_id=? ORDER BY position", (post_id,))]
        if c.execute("DELETE FROM post_saves WHERE post_id=? AND user_id=?", (post_id, me)).rowcount:
            c.execute("DELETE FROM saved_courses WHERE user_id=? AND source_post_id=?", (me, post_id))
        else:
            c.execute("INSERT INTO post_saves(post_id,user_id,created_at) VALUES(?,?,?)", (post_id, me, now()))
            c.executemany("INSERT OR IGNORE INTO saved_courses(user_id,course_id,source_post_id,created_at) VALUES(?,?,?,?)",
                          [(me, cid, post_id, now()) for cid in cids])
    return get_post(post_id, me, count_view=False)


def set_challenge(post_id: int, me: str, status: str | None) -> tuple[dict, dict]:
    """status: 'joined' | 'done' | None(참여 취소)"""
    with tx() as c:
        info = _post_owner(c, post_id)
        if info["type"] != "challenge":
            raise CommunityError("챌린지 글에서만 참여할 수 있어요.")
        if status is None:
            c.execute("DELETE FROM challenge_joins WHERE post_id=? AND user_id=?", (post_id, me))
        else:
            c.execute("""INSERT INTO challenge_joins(post_id,user_id,status,created_at) VALUES(?,?,?,?)
                         ON CONFLICT(post_id,user_id) DO UPDATE SET status=excluded.status""", (post_id, me, status, now()))
    return get_post(post_id, me, count_view=False), info


# ---- 댓글 (에타식 익명 번호) ------------------------------------------------------

def _comment_out(r, me: str | None, post_author: str, anon_no: dict[str, int]) -> dict:
    if r["deleted"]:
        return {"id": r["id"], "parent_id": r["parent_id"], "deleted": True, "body": "삭제된 댓글이에요.",
                "author": {"nickname": "", "anonymous": True, "is_me": False, "is_post_author": False},
                "created_at": r["created_at"]}
    is_pa = r["user_id"] == post_author
    if r["anonymous"]:
        nick = "익명(글쓴이)" if is_pa else f"익명{anon_no[r['user_id']]}"
        author = {"id": None, "nickname": nick, "anonymous": True}
    else:
        author = {"id": r["user_id"], "nickname": r["nickname"], "anonymous": False}
    author.update(is_me=r["user_id"] == me, is_post_author=is_pa)
    return {"id": r["id"], "parent_id": r["parent_id"], "deleted": False, "body": r["body"],
            "author": author, "created_at": r["created_at"]}


def list_comments(post_id: int, me: str | None) -> list[dict]:
    """부모 댓글 아래에 답글(replies)을 붙여 돌려준다. 익명 번호는 글 안에서 처음 쓴 순서대로 고정."""
    with tx() as c:
        post = c.execute("SELECT user_id FROM posts WHERE id=?", (post_id,)).fetchone()
        if not post:
            raise CommunityError("글을 찾을 수 없어요.", 404)
        rows = list(c.execute("""SELECT cm.*, u.nickname FROM comments cm JOIN users u ON u.id = cm.user_id
                                 WHERE cm.post_id=? ORDER BY cm.id""", (post_id,)))
    anon_no: dict[str, int] = {}
    for r in rows:
        if r["anonymous"] and r["user_id"] != post["user_id"] and r["user_id"] not in anon_no:
            anon_no[r["user_id"]] = len(anon_no) + 1
    tops, by_id = [], {}
    for r in rows:
        item = _comment_out(r, me, post["user_id"], anon_no)
        if r["parent_id"] is None:
            item["replies"] = []
            tops.append(item); by_id[r["id"]] = item
        elif r["parent_id"] in by_id:
            by_id[r["parent_id"]]["replies"].append(item)
    # 답글도 없는 삭제 댓글은 숨긴다
    return [t for t in tops if not (t["deleted"] and not t["replies"])]


def add_comment(post_id: int, me: str, body: str, parent_id: int | None, anonymous: bool) -> tuple[dict, dict, str | None]:
    """반환: (작성된 댓글, 글 정보, 알림 받을 부모 댓글 작성자)"""
    with tx() as c:
        info = _post_owner(c, post_id)
        parent_author = None
        if parent_id is not None:
            par = c.execute("SELECT id, parent_id, user_id FROM comments WHERE id=? AND post_id=?", (parent_id, post_id)).fetchone()
            if not par:
                raise CommunityError("답글을 달 댓글을 찾을 수 없어요.", 404)
            parent_id = par["parent_id"] or par["id"]      # 답글의 답글은 같은 묶음으로 (1단계 깊이)
            parent_author = par["user_id"]
        cur = c.execute("INSERT INTO comments(post_id,user_id,parent_id,body,anonymous,deleted,created_at) VALUES(?,?,?,?,?,0,?)",
                        (post_id, me, parent_id, body.strip(), int(anonymous), now()))
        cid = cur.lastrowid
    created = next(x for t in list_comments(post_id, me) for x in [t, *t.get("replies", [])] if x["id"] == cid)
    return created, info, parent_author


def delete_comment(comment_id: int, me: str) -> int:
    with tx() as c:
        row = c.execute("SELECT post_id, user_id FROM comments WHERE id=?", (comment_id,)).fetchone()
        if not row:
            raise CommunityError("댓글을 찾을 수 없어요.", 404)
        if row["user_id"] != me:
            raise CommunityError("내가 쓴 댓글만 지울 수 있어요.", 403)
        c.execute("UPDATE comments SET deleted=1 WHERE id=?", (comment_id,))
    return row["post_id"]


# ---- 랭킹 -------------------------------------------------------------------------

def _since(period: str) -> str | None:
    days = {"week": 7, "month": 30}.get(period)
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat() if days else None


# 랭킹은 2단계: ① 테이블별 GROUP BY 집계로 모든 글 점수를 한 번에 계산 → ② 상위 N개만 상세 조회.
# (POST_SELECT 의 글별 상관 서브쿼리를 전체 글에 돌리면 글 수 × 7번 인덱스 탐색이 생긴다 — 트러블슈팅 #2)
AGG_CTE = """
     l AS (SELECT post_id, COUNT(*) AS n FROM post_likes GROUP BY post_id),
     s AS (SELECT post_id, COUNT(*) AS n FROM post_saves GROUP BY post_id),
     c AS (SELECT post_id, COUNT(*) AS n FROM comments WHERE deleted = 0 GROUP BY post_id),
     j AS (SELECT post_id, COUNT(*) AS n, SUM(status = 'done') AS d FROM challenge_joins GROUP BY post_id)"""
AGG_JOIN = """FROM posts p LEFT JOIN l ON l.post_id = p.id LEFT JOIN s ON s.post_id = p.id
             LEFT JOIN c ON c.post_id = p.id LEFT JOIN j ON j.post_id = p.id"""
AGG_SCORE = "COALESCE(l.n,0)*3 + COALESCE(s.n,0)*4 + COALESCE(c.n,0)*2 + COALESCE(j.n,0)*3 + COALESCE(j.d,0)*5 + p.views/10"
RANK_SQL = f"""WITH {AGG_CTE}
SELECT p.id, {AGG_SCORE} AS score {AGG_JOIN}
{{where}}
ORDER BY score DESC, p.id DESC LIMIT :limit"""


def ranking_posts(me: str | None, period: str = "week", board: str | None = None, limit: int = 20) -> list[dict]:
    conds, params = [], {"limit": max(1, min(limit, 50))}
    since = _since(period)
    if since:
        conds.append("p.created_at >= :since"); params["since"] = since
    if board:
        conds.append("p.board_id = :board"); params["board"] = board
    where = ("WHERE " + " AND ".join(conds)) if conds else ""
    with tx() as c:
        ids = [r["id"] for r in c.execute(RANK_SQL.format(where=where), params)]
        if not ids:
            return []
        marks = ",".join(f":i{k}" for k in range(len(ids)))
        rows = _query(c, me, f"WHERE p.id IN ({marks})", {f"i{k}": v for k, v in enumerate(ids)})
        order = {pid: k for k, pid in enumerate(ids)}
        rows.sort(key=lambda r: order[r["id"]])
        posts = _render(c, rows, me)
    for i, p in enumerate(posts, start=1):
        p["rank"] = i
    return posts


def ranking_users(me: str | None, period: str = "week", limit: int = 20) -> list[dict]:
    """성덕 점수 = 익명 아닌 내 글 점수 합 + 챌린지 완료 × 5. 하나의 집계 쿼리로 계산한다."""
    since = _since(period)
    params = {"limit": max(1, min(limit, 50)), "since": since or ""}
    sql = f"""
    WITH {AGG_CTE},
    ps AS (SELECT p.user_id, COALESCE(l.n,0) AS likes, {AGG_SCORE} AS score {AGG_JOIN}
           WHERE p.anonymous = 0 AND (:since = '' OR p.created_at >= :since)),
    agg AS (SELECT user_id, SUM(score) AS post_score, COUNT(*) AS post_count, SUM(likes) AS likes FROM ps GROUP BY user_id),
    ch AS (SELECT user_id, COUNT(*) AS done FROM challenge_joins
           WHERE status = 'done' AND (:since = '' OR created_at >= :since) GROUP BY user_id)
    SELECT u.id, u.nickname, u.bio, COALESCE(agg.post_score,0) + COALESCE(ch.done,0)*5 AS score,
           COALESCE(agg.post_count,0) AS posts, COALESCE(agg.likes,0) AS likes, COALESCE(ch.done,0) AS challenges_done
    FROM users u LEFT JOIN agg ON agg.user_id = u.id LEFT JOIN ch ON ch.user_id = u.id
    WHERE COALESCE(agg.post_score,0) + COALESCE(ch.done,0) > 0
    ORDER BY score DESC, u.nickname LIMIT :limit"""
    with tx() as c:
        rows = list(c.execute(sql, params))
    return [{"rank": i, "id": r["id"], "nickname": r["nickname"], "bio": r["bio"] or "", "score": int(r["score"]),
             "posts": r["posts"], "likes": r["likes"], "challenges_done": r["challenges_done"], "is_me": r["id"] == me}
            for i, r in enumerate(rows, start=1)]


def user_profile(user_id: str, me: str | None) -> dict:
    with tx() as c:
        u = c.execute("SELECT id, nickname, bio, created_at FROM users WHERE id=?", (user_id,)).fetchone()
        if not u:
            raise CommunityError("사용자를 찾을 수 없어요.", 404)
        stats = c.execute("""SELECT
            (SELECT COUNT(*) FROM posts WHERE user_id=:u AND anonymous=0) AS posts,
            (SELECT COUNT(*) FROM comments WHERE user_id=:u AND deleted=0) AS comments,
            (SELECT COUNT(*) FROM challenge_joins WHERE user_id=:u AND status='done') AS challenges_done""",
                          {"u": user_id}).fetchone()
    rank = next((r for r in ranking_users(me, "all", 50) if r["id"] == user_id), None)
    return {"id": u["id"], "nickname": u["nickname"], "bio": u["bio"] or "", "joined_at": u["created_at"],
            "stats": dict(stats), "score": rank["score"] if rank else 0, "rank": rank["rank"] if rank else None,
            "is_me": user_id == me}
