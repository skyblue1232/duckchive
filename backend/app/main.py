"""FastAPI 진입점. 실행: uvicorn app.main:app --reload"""
from __future__ import annotations

import logging
import re
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import tools  # noqa: F401  Tool 등록
from .agents.logging_agent import logging_agent
from .config import settings
from .domain import courses
from .community.auth import AuthError
from .community.posts import CommunityError
from .community.seed import seed_community_if_empty
from .routers import auth, chat, community, internal, logs, messages, meta, places, plans, ws
from .routers import courses as courses_router
from .tools import notices


@asynccontextmanager
async def lifespan(_: FastAPI):
    courses.seed_if_empty()
    if settings.seed_community:
        seed_community_if_empty()
    else:
        from .community.posts import ensure_boards
        ensure_boards()
    notices.ensure_index()
    logging_agent.attach()      # 로깅 Agent는 이벤트 구독자로 붙는다 (없어도 메인 Agent는 동작)
    yield
    logging_agent.detach()


app = FastAPI(title="덕카이브 API", version="1.0.0", lifespan=lifespan,
              description="덕질 코스 도우미 Agent 백엔드 — 대화·계획·실행 로그·코스 피드·커뮤니티·쪽지(WebSocket)")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])
for r in (chat.router, plans.router, courses_router.router, logs.router, meta.router,
          auth.router, community.router, messages.router, places.router, ws.router, internal.router):
    app.include_router(r)

_RID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
access_log = logging.getLogger("duckchive.access")


@app.middleware("http")
async def request_id(request: Request, call_next):
    """X-Request-Id 를 이어받는다(core-api·Nginx 가 붙인 값). 두 서버 로그를 같은 id 로 이어 볼 수 있다."""
    rid = request.headers.get("x-request-id", "")
    if not _RID.match(rid):
        rid = uuid.uuid4().hex[:16]
    request.state.request_id = rid
    response = await call_next(request)
    response.headers["X-Request-Id"] = rid
    if request.url.path.startswith("/internal"):
        access_log.info("[%s] %s %s -> %s", rid, request.method, request.url.path, response.status_code)
    return response


@app.exception_handler(AuthError)
@app.exception_handler(CommunityError)
async def domain_error(_: Request, exc: AuthError | CommunityError):
    """도메인 오류는 사용자에게 보여 줄 문장 그대로 돌려준다."""
    return JSONResponse({"detail": str(exc)}, status_code=exc.status)


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    logging.getLogger("duckchive").exception("unhandled")
    return JSONResponse({"detail": "서버에서 문제가 생겼어요. 잠시 후 다시 시도해 주세요."}, status_code=500)
