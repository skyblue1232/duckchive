from fastapi import APIRouter, Header, HTTPException

from ..domain import courses as repo
from ..schemas import CourseCreate, ReactionIn

router = APIRouter(prefix="/api", tags=["courses"])


@router.get("/courses")
def list_courses(category: str | None = None, q: str | None = None, x_device_id: str | None = Header(default=None)):
    return {"courses": repo.list_courses(category, q, x_device_id),
            "categories": [{"id": k, "label": v} for k, v in repo.CATEGORY_LABELS.items()]}


@router.get("/courses/{course_id}")
def get_course(course_id: str, x_device_id: str | None = Header(default=None)):
    c = repo.get_course(course_id, x_device_id)
    if not c:
        raise HTTPException(404, "코스를 찾을 수 없어요.")
    return c


@router.post("/courses", status_code=201)
def create_course(body: CourseCreate):
    return repo.create_course(body.model_dump())


@router.post("/courses/{course_id}/reactions")
def react(course_id: str, body: ReactionIn, x_device_id: str = Header(default="anon")):
    c = repo.toggle_reaction(course_id, x_device_id, body.kind)
    if not c:
        raise HTTPException(404, "코스를 찾을 수 없어요.")
    return c
