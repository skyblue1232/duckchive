import uuid
from datetime import date

from fastapi import APIRouter

from ..agents import engine
from ..agents.memory import memory
from ..schemas import ChatRequest

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
def chat(req: ChatRequest):
    """대화 요청. 응답: reply + 판단 근거(basis) + 실행 단계(steps) + 로깅 Agent 판정(verdict)."""
    sid = req.session_id or "s-" + uuid.uuid4().hex[:10]
    ctx = req.context.model_dump(exclude_none=True) if req.context else {}
    today = date.fromisoformat(req.today) if req.today else None
    return engine.chat(sid, req.message, ctx, req.mode, req.worker_llm, today)


@router.delete("/chat/{session_id}/memory", status_code=204)
def reset_memory(session_id: str):
    memory.clear(session_id)
