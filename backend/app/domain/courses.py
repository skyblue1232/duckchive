"""코스(원본) 저장소: 시드, 목록, 생성, 반응."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from ..data import seed
from . import categories as cats
from ..db import dumps, loads, tx

REACTION_KINDS = {"want": "나도 해보고 싶어요", "helpful": "도움 됐어요"}
_BASE_REACTIONS = {"course-saengka-3": {"want": 128, "helpful": 41}, "course-sungji-1": {"want": 86, "helpful": 30},
                   "course-daily-1": {"want": 22, "helpful": 9}, "course-combo-1": {"want": 54, "helpful": 17}}


def seed_if_empty() -> None:
    with tx() as c:
        if c.execute("SELECT COUNT(*) FROM courses").fetchone()[0] == 0:
            for co in seed.COURSES:
                co = cats.normalize(co)
                c.execute("INSERT INTO courses(id,data,created_at) VALUES(?,?,?)",
                          (co["id"], dumps(co), co["created_at"]))
        if c.execute("SELECT COUNT(*) FROM calendar_events").fetchone()[0] == 0:
            for e in seed.CALENDAR_EVENTS:
                c.execute("INSERT INTO calendar_events VALUES(?,?,?,?,?,?,?)",
                          (e["id"], e["plan_id"], e["title"], e["date"], e["start_time"], e["end_time"], e["source"]))
    migrate_categories()


def migrate_categories() -> int:
    """예전 6분류로 저장된 코스 문서를 새 체계(대분류·소분류)로 고친다. 고친 개수를 돌려준다."""
    changed = 0
    with tx() as c:
        for r in c.execute("SELECT id, data FROM courses").fetchall():
            doc = loads(r["data"])
            new = cats.normalize(doc)
            if new != doc:
                c.execute("UPDATE courses SET data=? WHERE id=?", (dumps(new), r["id"]))
                changed += 1
    return changed


def _with_reactions(course: dict, device_id: str | None = None) -> dict:
    base = _BASE_REACTIONS.get(course["id"], {"want": 0, "helpful": 0})
    with tx() as c:
        counts = {k: base[k] + c.execute("SELECT COUNT(*) FROM reactions WHERE course_id=? AND kind=?",
                                         (course["id"], k)).fetchone()[0] for k in REACTION_KINDS}
        # 도전한 수 = 이 코스로 만든 일정 수 (+ 시연용 시드 기준값). 화면의 인기 기준은 이 숫자 하나다.
        challengers = base["helpful"] + c.execute("SELECT COUNT(*) FROM plans WHERE course_id=?",
                                                  (course["id"],)).fetchone()[0]
        mine = []
        if device_id:
            mine = [r["kind"] for r in c.execute("SELECT kind FROM reactions WHERE course_id=? AND device_id=?",
                                                 (course["id"], device_id))]
    return {**course, "reactions": counts, "my_reactions": mine, "challengers": challengers}


def list_courses(category: str | None = None, q: str | None = None, device_id: str | None = None,
                 subcategory: str | None = None) -> list[dict]:
    with tx() as c:
        rows = [cats.normalize(loads(r["data"])) for r in c.execute("SELECT data FROM courses ORDER BY created_at DESC")]
    if category:
        try:
            cat, sub = cats.resolve(category, subcategory)
        except ValueError:
            return []
        legacy_sub = category in cats.LEGACY and category not in cats.TAXONOMY   # 예전 값(sungji 등)은 소분류까지 좁힌다
        rows = [r for r in rows if r["category"] == cat and (not (subcategory or legacy_sub) or r["subcategory"] == sub)]
    if q:
        ql = q.lower()
        rows = [r for r in rows if ql in (r["title"] + r["artist"] + r["summary"]).lower()]
    return [_with_reactions(r, device_id) for r in rows]


def get_course(course_id: str, device_id: str | None = None) -> dict | None:
    with tx() as c:
        row = c.execute("SELECT data FROM courses WHERE id=?", (course_id,)).fetchone()
    return _with_reactions(cats.normalize(loads(row["data"])), device_id) if row else None


def create_course(payload: dict, author_id: str | None = None) -> dict:
    cid = "course-" + uuid.uuid4().hex[:8]
    missions = []
    for i, m in enumerate(payload["missions"], start=1):
        missions.append({"id": f"m{i}", "order": i, "title": m["title"], "place_name": m.get("place_name") or "",
                         "address": m.get("address") or "", "lat": m.get("lat"), "lng": m.get("lng"),
                         "kind": m.get("kind") or "visit", "dwell_min": m.get("dwell_min") or 20,
                         "optional": m.get("optional", True), "event_bound": False,
                         "relation": {"text": m.get("relation_text") or "작성자가 직접 등록",
                                      "source": m.get("relation_source") or "코스 작성자",
                                      "checked_at": datetime.now().date().isoformat()}})
    cat, sub = cats.resolve(payload["category"], payload.get("subcategory"))
    course = {"id": cid, "title": payload["title"], **cats.labels(cat, sub),
              "duration_label": (payload.get("duration_label") or "").strip()[:20] if cat == "challenge" else "",
              "artist": payload.get("artist") or "", "creator": {"name": payload.get("creator") or "나", "badge": "새 덕후"},
              "summary": payload.get("summary") or "", "event_id": None, "performance_id": None, "event_period": None,
              "sample": False, "created_at": datetime.now(timezone.utc).isoformat(), "missions": missions}
    with tx() as c:
        c.execute("INSERT INTO courses(id,data,created_at,author_id) VALUES(?,?,?,?)",
                  (cid, dumps(course), course["created_at"], author_id))
    return _with_reactions(course)


def toggle_reaction(course_id: str, device_id: str, kind: str) -> dict | None:
    if kind not in REACTION_KINDS or get_course(course_id) is None:
        return None
    with tx() as c:
        cur = c.execute("SELECT 1 FROM reactions WHERE course_id=? AND device_id=? AND kind=?",
                        (course_id, device_id, kind)).fetchone()
        if cur:
            c.execute("DELETE FROM reactions WHERE course_id=? AND device_id=? AND kind=?", (course_id, device_id, kind))
        else:
            c.execute("INSERT INTO reactions VALUES(?,?,?)", (course_id, device_id, kind))
    return get_course(course_id, device_id)
