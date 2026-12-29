"""서버 간 내부 API (core-api → 이 서버). 게이트웨이(Nginx)는 /internal 을 밖으로 열지 않는다.

`X-Internal-Token` 이 맞아야 한다. 코스 본문은 이 서버가 가지고, core-api(커뮤니티)는 표시용 미니 박스만 묶어서 가져간다.
"""
from __future__ import annotations

import hmac

from fastapi import APIRouter, Header, HTTPException, Query

from ..community.posts import course_mini
from ..config import settings
from ..db import loads, tx

router = APIRouter(prefix="/internal", tags=["internal"], include_in_schema=False)

MAX_IDS = 200


def _check(token: str | None) -> None:
    if not token or not hmac.compare_digest(token, settings.internal_token):
        raise HTTPException(401, "internal token required")


@router.get("/courses")
def courses(ids: str = Query(default=""), x_internal_token: str | None = Header(default=None)):
    """`?ids=a,b,c` → `{courses: [미니 박스…]}`. 없는 id 는 빠진다. 한 번에 최대 200개."""
    _check(x_internal_token)
    wanted = list(dict.fromkeys(i.strip() for i in ids.split(",") if i.strip()))[:MAX_IDS]
    if not wanted:
        return {"courses": []}
    marks = ",".join("?" * len(wanted))
    with tx() as c:
        rows = {r["id"]: loads(r["data"]) for r in c.execute(f"SELECT id, data FROM courses WHERE id IN ({marks})", wanted)}
    return {"courses": [course_mini(rows[i]) for i in wanted if i in rows]}
