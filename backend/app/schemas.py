"""API 요청 모델 (Pydantic). 응답은 도메인 dict를 그대로 직렬화한다."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

HM = r"^([01]\d|2[0-3]):[0-5]\d$"
YMD = r"^\d{4}-\d{2}-\d{2}$"


class ChatContext(BaseModel):
    plan_id: str | None = None
    course_id: str | None = None
    mission_id: str | None = None
    now_time: str | None = Field(default=None, pattern=HM)


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str = Field(min_length=1, max_length=500)
    context: ChatContext | None = None
    mode: Literal["basic", "pw"] = "pw"            # basic: 단일 흐름 / pw: Planner·Worker + 로깅 Agent 검증
    worker_llm: bool = True                         # Worker의 LLM 판단 사용 여부 (pw에서만 의미)
    today: str | None = Field(default=None, pattern=YMD)   # 시연·테스트용 기준일


class Concert(BaseModel):
    performance_id: str | None = None
    name: str | None = None
    venue: str | None = None
    entry_time: str | None = Field(default=None, pattern=HM)


class PlanCreate(BaseModel):
    course_id: str
    visit_date: str = Field(pattern=YMD)
    start_time: str | None = Field(default=None, pattern=HM)
    end_time: str | None = Field(default=None, pattern=HM)
    selected_ids: list[str] | None = None
    pinned_id: str | None = None
    concert: Concert | None = None
    margin_min: int = Field(default=10, ge=0, le=120)
    title: str | None = Field(default=None, max_length=80)


class PlanPatch(BaseModel):
    title: str | None = Field(default=None, max_length=80)
    visit_date: str | None = Field(default=None, pattern=YMD)
    start_time: str | None = Field(default=None, pattern=HM)
    end_time: str | None = Field(default=None, pattern=HM)
    selected_ids: list[str] | None = None
    pinned_mission_id: str | None = None
    margin_min: int | None = Field(default=None, ge=0, le=120)
    concert: Concert | None = None


class MissionPatch(BaseModel):
    done: bool | None = None
    note: str | None = Field(default=None, max_length=200)
    photo: str | None = Field(default=None, max_length=400_000)   # data URL (클라이언트에서 축소)
    public: bool | None = None


class MissionIn(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    place_name: str | None = None
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    kind: Literal["photo", "message", "goods", "visit", "eat"] = "visit"
    dwell_min: int = Field(default=20, ge=1, le=600)
    optional: bool = True
    relation_text: str | None = None
    relation_source: str | None = None


class CourseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    category: Literal["tour", "challenge", "course", "dukku",
                      "saengka", "sungji", "daily", "sonminsu", "combo", "trip"]   # 아래 6개는 예전 값(자동 변환)
    subcategory: str | None = Field(default=None, max_length=20)
    duration_label: str | None = Field(default=None, max_length=20)   # 챌린지 기간 표시: '100일', '1년' 등
    artist: str | None = None
    summary: str | None = Field(default=None, max_length=200)
    creator: str | None = None
    missions: list[MissionIn] = Field(min_length=1, max_length=12)


class ReactionIn(BaseModel):
    kind: Literal["want", "helpful"]


# ---- 커뮤니티 -------------------------------------------------------------

class SignupIn(BaseModel):
    username: str = Field(min_length=4, max_length=20)
    password: str = Field(min_length=8, max_length=72)
    nickname: str = Field(min_length=1, max_length=12)


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1, max_length=72)


class ProfilePatch(BaseModel):
    nickname: str | None = Field(default=None, max_length=12)
    bio: str | None = Field(default=None, max_length=80)


class PostCreate(BaseModel):
    board_id: str
    title: str = Field(min_length=1, max_length=60)
    body: str = Field(min_length=1, max_length=3000)
    payload: dict | None = None
    course_ids: list[str] | None = Field(default=None, max_length=5)
    anonymous: bool = False


class PostPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=60)
    body: str | None = Field(default=None, min_length=1, max_length=3000)
    payload: dict | None = None
    course_ids: list[str] | None = Field(default=None, max_length=5)


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=500)
    parent_id: int | None = None
    anonymous: bool = True


class ChallengeIn(BaseModel):
    status: Literal["joined", "done"] | None = "joined"


class SavedCoursesIn(BaseModel):
    course_ids: list[str] = Field(min_length=1, max_length=50)
    source_post_id: int | None = None


class MessageIn(BaseModel):
    to: str
    body: str = Field(min_length=1, max_length=500)
