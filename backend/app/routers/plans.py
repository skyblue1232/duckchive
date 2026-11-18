from fastapi import APIRouter, Depends, HTTPException

from ..community.auth import member_user
from ..domain import plans as repo
from ..schemas import MissionPatch, PlanCreate, PlanPatch
from ..tools import registry

router = APIRouter(prefix="/api", tags=["plans"])


def _nf():
    return HTTPException(404, "계획을 찾을 수 없어요.")


@router.get("/plans")
def list_plans(date: str | None = None):
    return {"plans": repo.list_plans(date)}


@router.post("/plans", status_code=201)
def create_plan(body: PlanCreate):
    """저장은 막지 않되, 같은 날짜에 시간이 겹치는 계획이 있으면 conflicts로 알린다 (F3015)."""
    res = repo.create_plan(body.course_id, body.visit_date, body.start_time, body.end_time, body.selected_ids,
                           body.pinned_id, body.concert.model_dump() if body.concert else None, body.margin_min, body.title)
    if not res:
        raise HTTPException(404, "코스를 찾을 수 없어요.")
    return res


@router.get("/plans/{plan_id}")
def get_plan(plan_id: str):
    p = repo.get_plan(plan_id)
    if not p:
        raise _nf()
    return {"plan": p, "conflicts": repo.conflicts_for(p)}


@router.patch("/plans/{plan_id}")
def patch_plan(plan_id: str, body: PlanPatch):
    res = repo.update_plan(plan_id, body.model_dump(exclude_unset=True))
    if not res:
        raise _nf()
    return res


@router.delete("/plans/{plan_id}", status_code=204)
def delete_plan(plan_id: str):
    if not repo.delete_plan(plan_id):
        raise _nf()


@router.patch("/plans/{plan_id}/missions/{mission_id}")
def patch_mission(plan_id: str, mission_id: str, body: MissionPatch):
    p = repo.set_mission_state(plan_id, mission_id, body.done, body.note, body.photo, body.public)
    if not p:
        raise HTTPException(404, "계획 또는 미션을 찾을 수 없어요.")
    return {"plan": p}


@router.post("/plans/{plan_id}/share")
def share(plan_id: str):
    slug = repo.make_share(plan_id)
    if not slug:
        raise _nf()
    return {"slug": slug, "path": f"/s/{slug}"}


@router.get("/share/{slug}")
def public_card(slug: str):
    c = repo.public_card(slug)
    if not c:
        raise HTTPException(404, "공유 카드를 찾을 수 없어요.")
    return c


@router.get("/badges")
def badges():
    return {"badges": repo.badges()}


@router.post("/plans/{plan_id}/calendar")
def register_calendar(plan_id: str, _: str | None = Depends(member_user)):
    """확정한 계획을 캘린더에 등록(회원 전용 — 외부 캘린더 API). 계획 ID만 받고 제목·시각은 저장소에서 읽는다 (F3023)."""
    return registry.call("calendar_register_plan", {"plan_id": plan_id})
