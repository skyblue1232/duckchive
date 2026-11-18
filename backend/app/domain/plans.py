"""내 계획 저장소 (F3015–F3016). 원본 코스와 내 실행 기록을 분리해 보관한다."""
from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timezone

from ..db import dumps, loads, tx
from . import courses as course_repo


def hm_to_min(t: str | None) -> int | None:
    if not t:
        return None
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def min_to_hm(m: int) -> str:
    m = int(m)
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def _overlaps(a: dict, b: dict) -> bool:
    s1, e1, s2, e2 = (hm_to_min(a.get("start_time")), hm_to_min(a.get("end_time")),
                      hm_to_min(b.get("start_time")), hm_to_min(b.get("end_time")))
    if None in (s1, e1, s2, e2):
        return False
    return s1 < e2 and s2 < e1


def conflicts_for(plan: dict, exclude_id: str | None = None) -> list[dict]:
    out = []
    for p in list_plans(date=plan["visit_date"]):
        if p["id"] != (exclude_id or plan.get("id")) and _overlaps(plan, p):
            out.append({"id": p["id"], "title": p["title"], "start_time": p["start_time"], "end_time": p["end_time"]})
    return out


def progress(plan: dict) -> dict:
    states = plan.get("states", {})
    allm = plan["missions"]
    sel = [m for m in allm if m.get("selected")]
    done = lambda m: states.get(m["id"], {}).get("done")  # noqa: E731
    o_done, p_done = sum(1 for m in allm if done(m)), sum(1 for m in sel if done(m))
    return {"origin_done": o_done, "origin_total": len(allm), "personal_done": p_done, "personal_total": len(sel),
            "origin_complete": len(allm) > 0 and o_done == len(allm),
            "personal_complete": len(sel) > 0 and p_done == len(sel)}


def _out(plan: dict) -> dict:
    return {**plan, "progress": progress(plan)}


def create_plan(course_id: str, visit_date: str, start_time: str | None, end_time: str | None,
                selected_ids: list[str] | None = None, pinned_id: str | None = None,
                concert: dict | None = None, margin_min: int = 10, title: str | None = None) -> dict | None:
    course = course_repo.get_course(course_id)
    if not course:
        return None
    sel = set(selected_ids) if selected_ids else {m["id"] for m in course["missions"]}
    missions = [{**{k: v for k, v in m.items()}, "selected": m["id"] in sel} for m in course["missions"]]
    plan = {"id": "plan-" + uuid.uuid4().hex[:8], "course_id": course_id, "course_title": course["title"],
            "title": title or course["title"], "visit_date": visit_date, "start_time": start_time, "end_time": end_time,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "missions": missions, "pinned_mission_id": pinned_id, "concert": concert, "margin_min": margin_min,
            "states": {}, "shared_slug": None,
            "origin": {"creator": course["creator"], "course_id": course_id, "sample": course.get("sample", False)}}
    conflicts = conflicts_for(plan, exclude_id="__new__")
    with tx() as c:
        c.execute("INSERT INTO plans(id,course_id,data,visit_date,start_time,end_time,created_at) VALUES(?,?,?,?,?,?,?)", (plan["id"], course_id, dumps(plan), visit_date,
                                                              start_time, end_time, plan["created_at"]))
    return {"plan": _out(plan), "conflicts": conflicts}


def get_plan(plan_id: str) -> dict | None:
    with tx() as c:
        row = c.execute("SELECT data FROM plans WHERE id=?", (plan_id,)).fetchone()
    return _out(loads(row["data"])) if row else None


def list_plans(date: str | None = None) -> list[dict]:
    with tx() as c:
        q, args = "SELECT data FROM plans", ()
        if date:
            q, args = q + " WHERE visit_date=?", (date,)
        rows = c.execute(q + " ORDER BY visit_date, start_time", args).fetchall()
    return [_out(loads(r["data"])) for r in rows]


def _save(plan: dict) -> None:
    plan.pop("progress", None)
    with tx() as c:
        c.execute("UPDATE plans SET data=?, visit_date=?, start_time=?, end_time=? WHERE id=?",
                  (dumps(plan), plan["visit_date"], plan.get("start_time"), plan.get("end_time"), plan["id"]))


def update_plan(plan_id: str, patch: dict) -> dict | None:
    plan = get_plan(plan_id)
    if not plan:
        return None
    for k in ("title", "visit_date", "start_time", "end_time", "pinned_mission_id", "margin_min", "concert"):
        if k in patch and patch[k] is not None:
            plan[k] = patch[k]
    if patch.get("selected_ids") is not None:
        sel = set(patch["selected_ids"])
        for m in plan["missions"]:
            m["selected"] = m["id"] in sel
    _save(plan)
    return {"plan": _out(plan), "conflicts": conflicts_for(plan)}


def delete_plan(plan_id: str) -> bool:
    with tx() as c:
        n = c.execute("DELETE FROM plans WHERE id=?", (plan_id,)).rowcount
        c.execute("DELETE FROM shares WHERE plan_id=?", (plan_id,))
    return n > 0


def set_mission_state(plan_id: str, mission_id: str, done: bool | None, note: str | None,
                      photo: str | None, public: bool | None) -> dict | None:
    plan = get_plan(plan_id)
    if not plan or mission_id not in {m["id"] for m in plan["missions"]}:
        return None
    st = plan["states"].setdefault(mission_id, {"done": False, "note": "", "photo": None, "public": False, "done_at": None})
    if done is not None:
        st["done"] = done
        st["done_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds") if done else None
    if note is not None:
        st["note"] = note[:200]
    if photo is not None:
        st["photo"] = photo or None
    if public is not None:
        st["public"] = public
    _save(plan)
    return _out(plan)


def make_share(plan_id: str) -> str | None:
    plan = get_plan(plan_id)
    if not plan:
        return None
    with tx() as c:
        row = c.execute("SELECT slug FROM shares WHERE plan_id=?", (plan_id,)).fetchone()
        if row:
            return row["slug"]
        slug = secrets.token_urlsafe(6)
        c.execute("INSERT INTO shares VALUES(?,?,?)", (slug, plan_id, datetime.now(timezone.utc).isoformat()))
    plan["shared_slug"] = slug
    _save(plan)
    return slug


def public_card(slug: str) -> dict | None:
    """공유 링크용 공개 뷰. 개인 일정·비공개 기록은 제외한다."""
    with tx() as c:
        row = c.execute("SELECT plan_id FROM shares WHERE slug=?", (slug,)).fetchone()
    plan = get_plan(row["plan_id"]) if row else None
    if not plan:
        return None
    pr = plan["progress"]
    missions = []
    for m in plan["missions"]:
        st = plan["states"].get(m["id"], {})
        pub = bool(st.get("done") and st.get("public"))
        missions.append({"id": m["id"], "title": m["title"], "place_name": m["place_name"], "done": bool(st.get("done")),
                         "note": st.get("note") if pub else None, "photo": st.get("photo") if pub else None})
    return {"slug": slug, "course_id": plan["course_id"], "course_title": plan["course_title"],
            "creator": plan["origin"]["creator"], "progress": pr, "missions": missions,
            "completed_at": plan["visit_date"], "sample": plan["origin"].get("sample", False)}


def badges() -> dict:
    """도감/뱃지 집계: 카테고리별 완주한 코스 수."""
    out: dict[str, dict] = {}
    for p in list_plans():
        c = course_repo.get_course(p["course_id"])
        if not c:
            continue
        b = out.setdefault(c["category"], {"label": c["category_label"], "plans": 0, "completed": 0})
        b["plans"] += 1
        if p["progress"]["origin_complete"] or p["progress"]["personal_complete"]:
            b["completed"] += 1
    return out
