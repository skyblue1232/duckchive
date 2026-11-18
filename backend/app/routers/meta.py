from fastapi import APIRouter

from ..agents import engine, llm
from ..config import settings
from ..tools import registry
from ..tools.calendar import calendar_list_events

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/meta")
def meta():
    """키는 존재 여부만 알린다. 값과 원본 오류는 절대 노출하지 않는다 (NF3002)."""
    keys = settings.key_status()
    missing = [k for k, v in keys.items() if not v]
    hint = None
    if missing:
        hint = "API 키가 일부 없어요. backend/.env에 키를 넣어 주세요 (README 참고). " + (
            "지금은 예시 데이터로 동작해요." if settings.demo_mode else "키가 없는 기능은 사용할 수 없어요.")
    return {"keys": keys, "missing_keys": missing, "demo_mode": settings.demo_mode, "llm_available": llm.available(),
            "replan_limit": settings.replan_limit, "worker_retry_limit": settings.worker_retry_limit,
            "calendar_backend": settings.calendar_backend, "setup_hint": hint,
            "member_only": settings.member_only, "chat_per_hour": settings.chat_per_hour}


@router.get("/meta/tools")
def tools():
    return {"tools": registry.describe()}


@router.get("/meta/graph")
def graph():
    return engine.graph_structure()


@router.get("/calendar/events")
def calendar_events(date: str):
    return calendar_list_events(date)
