import uuid
from datetime import date

from fastapi import APIRouter, Depends, Header

from ..agents import engine
from ..agents.memory import memory
from ..community.auth import chat_quota, member_user
from ..schemas import ChatRequest

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
def chat(req: ChatRequest, uid: str | None = Depends(member_user), x_device_id: str = Header(default="anon")):
    """대화 요청(회원 전용 — LLM·외부 API 비용). 응답: reply + 판단 근거(basis) + 실행 단계(steps) + 로깅 Agent 판정(verdict)."""
    chat_quota(uid, x_device_id)
    sid = req.session_id or "s-" + uuid.uuid4().hex[:10]
    ctx = req.context.model_dump(exclude_none=True) if req.context else {}
    today = date.fromisoformat(req.today) if req.today else None
    return engine.chat(sid, req.message, ctx, req.mode, req.worker_llm, today)


@router.delete("/chat/{session_id}/memory", status_code=204)
def reset_memory(session_id: str, _: str | None = Depends(member_user)):
    memory.clear(session_id)
