"""실행 로그 조회·삭제 (F3014). 수정(PUT/PATCH) 경로는 의도적으로 두지 않는다."""
from fastapi import APIRouter, Depends, HTTPException

from ..agents.logging_agent import logging_agent
from ..community.auth import member_user

# 실행 로그에는 대화 원문이 담기므로 회원만 본다
router = APIRouter(prefix="/api", tags=["logs"], dependencies=[Depends(member_user)])


@router.get("/logs")
def list_logs():
    return {"sessions": logging_agent.list_sessions()}


@router.get("/logs/runs/{run_id}/verdict")
def get_verdict(run_id: str):
    v = logging_agent.get_verdict(run_id)
    if not v:
        raise HTTPException(404, "판정 결과가 없어요.")
    return v


@router.get("/logs/{session_id}")
def get_log(session_id: str):
    s = logging_agent.get_session(session_id)
    if not s:
        raise HTTPException(404, "실행 로그를 찾을 수 없어요.")
    return s


@router.delete("/logs/{session_id}", status_code=204)
def delete_log(session_id: str):
    if not logging_agent.delete_session(session_id):
        raise HTTPException(404, "실행 로그를 찾을 수 없어요.")
