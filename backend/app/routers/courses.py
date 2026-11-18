from fastapi import APIRouter, Depends, Header, HTTPException

from ..community.auth import get_user, optional_user

from ..domain import categories as cats
from ..domain import courses as repo
from ..schemas import CourseCreate, ReactionIn

router = APIRouter(prefix="/api", tags=["courses"])


@router.get("/courses")
def list_courses(category: str | None = None, sub: str | None = None, q: str | None = None,
                 x_device_id: str | None = Header(default=None)):
    """category: 대분류(tour|challenge|course|dukku, 예전 값도 허용) · sub: 소분류"""
    return {"courses": repo.list_courses(category, q, x_device_id, sub), "categories": cats.tree()}


@router.get("/courses/{course_id}")
def get_course(course_id: str, x_device_id: str | None = Header(default=None)):
    c = repo.get_course(course_id, x_device_id)
    if not c:
        raise HTTPException(404, "코스를 찾을 수 없어요.")
    return c


@router.post("/courses", status_code=201)
def create_course(body: CourseCreate, me: str | None = Depends(optional_user)):
    """로그인 상태면 작성자로 기록하고 닉네임을 만든 사람으로 쓴다 (커뮤니티 코스 자랑에 바로 붙일 수 있게)."""
    data = body.model_dump()
    if me:
        data["creator"] = get_user(me)["nickname"]
    return repo.create_course(data, author_id=me)


@router.post("/courses/{course_id}/reactions")
def react(course_id: str, body: ReactionIn, x_device_id: str = Header(default="anon")):
    c = repo.toggle_reaction(course_id, x_device_id, body.kind)
    if not c:
        raise HTTPException(404, "코스를 찾을 수 없어요.")
    return c
