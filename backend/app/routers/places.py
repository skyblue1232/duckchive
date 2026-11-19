"""장소 검색·코스 동선·길찾기·주변 장소·여행 코스 제안 API.

모두 외부 API(카카오·TMAP)를 부르므로 회원 전용(MEMBER_ONLY). 같은 장소·구간은 DB 캐시를 재사용한다.
사용자 위치(GPS)는 받지 않는다 — 출발지는 사용자가 입력한 장소 이름으로만 정한다.
"""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from ..community.auth import member_user
from ..domain import courses as course_repo
from ..domain import routes
from ..tools import registry
from ..tools.transit import CATEGORIES

router = APIRouter(prefix="/api", tags=["places"], dependencies=[Depends(member_user)])
Mode = Literal["auto", "walk", "transit"]


def _tool_error(r: dict) -> HTTPException:
    code = r["error"]["code"]
    status = {"NO_RESULT": 404, "INVALID_INPUT": 422}.get(code, 503)
    msg = r["error"]["message"] if status != 503 else "지금 장소 정보를 불러올 수 없어요. 잠시 후 다시 시도해 주세요."
    return HTTPException(status, msg)


@router.get("/places/search")
def search(q: str = Query(min_length=1, max_length=60)):
    """코스 만들기·출발지 입력용 장소 검색 (카카오 로컬 키워드)."""
    r = registry.call("kakao_search_places", {"query": q})
    if not r["ok"]:
        if r["error"]["code"] == "NO_RESULT":
            return {"places": []}
        raise _tool_error(r)
    return {"places": r["data"]["places"], "estimated": bool((r.get("meta") or {}).get("demo"))}


@router.get("/places/nearby")
def nearby(lat: float, lng: float, category: Literal["cafe", "food", "tour", "culture", "subway"] = "cafe",
           radius: int = Query(800, ge=100, le=20000), name: str = "선택한 장소"):
    return routes.nearby({"name": name, "lat": lat, "lng": lng}, category, radius)


@router.get("/courses/{course_id}/route")
def course_route(course_id: str, mode: Mode = "auto", origin: str | None = Query(default=None, max_length=60)):
    """코스 미션 순서대로 이동 경로. mode=auto 는 가까우면 도보, 멀면 대중교통. origin 은 출발지 장소 이름."""
    course = course_repo.get_course(course_id)
    if not course:
        raise HTTPException(404, "코스를 찾을 수 없어요.")
    start = None
    if origin:
        start = routes.geocode(origin)
        if not start:
            raise HTTPException(404, f"출발지 '{origin}'을(를) 찾지 못했어요.")
    return routes.course_route(course, mode, start)


@router.get("/routes")
def route(from_: str = Query(alias="from", min_length=1, max_length=60), to: str = Query(min_length=1, max_length=60),
          mode: Mode = "auto"):
    r = routes.place_to_place(from_, to, mode)
    if r.get("error"):
        raise HTTPException(404, f"'{', '.join(r['missing'])}'을(를) 찾지 못했어요.")
    return r


@router.get("/trips/suggest")
def suggest(area: str = Query(min_length=1, max_length=30)):
    r = routes.suggest_trip(area)
    if r.get("error"):
        raise HTTPException(404, f"'{area}' 주변에서 코스로 묶을 장소를 찾지 못했어요.")
    return r


@router.get("/places/categories")
def categories():
    return {"categories": [{"id": k, "label": v[1]} for k, v in CATEGORIES.items()]}
