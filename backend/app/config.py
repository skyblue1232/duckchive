"""실행 설정. 모든 비밀값은 환경변수로만 읽는다 (NF3001)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

_BACKEND = Path(__file__).resolve().parent.parent
load_dotenv(_BACKEND / ".env")              # backend/.env 가 있으면 먼저
load_dotenv(_BACKEND.parent / ".env")       # 루트 .env (core-api·compose 와 공용) — 이미 있는 값은 덮지 않는다


GMS_BASE_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"


def _bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    return default if v is None else v.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass
class Settings:
    # SSAFY GMS 키만 넣으면 된다(GMS_KEY 또는 OPENAI_API_KEY). 엔드포인트는 GMS 가 기본값이고,
    # OpenAI 등 다른 곳을 쓸 때만 OPENAI_BASE_URL 을 지정한다.
    openai_api_key: str = field(default_factory=lambda: os.getenv("GMS_KEY") or os.getenv("OPENAI_API_KEY", ""))
    openai_base_url: str = field(default_factory=lambda: os.getenv("OPENAI_BASE_URL") or GMS_BASE_URL)
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o-mini"))
    kopis_key: str = field(default_factory=lambda: os.getenv("KOPIS_API_KEY", ""))
    kakao_key: str = field(default_factory=lambda: os.getenv("KAKAO_REST_API_KEY", ""))
    tmap_key: str = field(default_factory=lambda: os.getenv("TMAP_APP_KEY", ""))
    demo_mode: bool = field(default_factory=lambda: _bool("DEMO_MODE", True))
    replan_limit: int = field(default_factory=lambda: int(os.getenv("REPLAN_LIMIT", "3")))
    worker_retry_limit: int = field(default_factory=lambda: int(os.getenv("WORKER_RETRY_LIMIT", "2")))
    calendar_backend: str = field(default_factory=lambda: os.getenv("CALENDAR_BACKEND", "local"))
    db_path: str = field(default_factory=lambda: os.getenv("DB_PATH", "./data/duckchive.sqlite3"))
    # 로그인 토큰 서명 키. core-api(Spring)와 같은 값을 쓴다(JWT HS256, 32바이트 이상). 운영에서는 반드시 환경변수로.
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY", "dev-only-duckchive-secret-change-me-0123456789"))
    # core-api → 이 서버 내부 API(/internal/*) 호출용 공유 토큰
    internal_token: str = field(default_factory=lambda: os.getenv("INTERNAL_TOKEN", "dev-internal-token"))
    token_ttl_hours: int = field(default_factory=lambda: int(os.getenv("TOKEN_TTL_HOURS", "336")))
    # 게스트/회원 구분: true 면 비용이 드는 기능(AI 대화·외부 캘린더)과 커뮤니티 글은 로그인한 회원만
    member_only: bool = field(default_factory=lambda: _bool("MEMBER_ONLY", True))
    chat_per_hour: int = field(default_factory=lambda: int(os.getenv("CHAT_PER_HOUR", "60")))   # 회원 1명당 AI 대화 상한(0=무제한)
    seed_community: bool = field(default_factory=lambda: _bool("SEED_COMMUNITY", True))
    cors_origins: list[str] = field(
        default_factory=lambda: [o.strip() for o in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
    )

    def key_status(self) -> dict[str, bool]:
        """키 존재 여부만 노출한다. 값은 절대 노출하지 않는다 (NF3002)."""
        return {
            "llm": bool(self.openai_api_key),
            "kopis": bool(self.kopis_key),
            "kakao": bool(self.kakao_key),
            "tmap": bool(self.tmap_key),
        }


settings = Settings()
