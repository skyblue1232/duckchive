"""실행 설정. 모든 비밀값은 환경변수로만 읽는다 (NF3001)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    return default if v is None else v.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass
class Settings:
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_base_url: str = field(default_factory=lambda: os.getenv("OPENAI_BASE_URL", ""))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o-mini"))
    kopis_key: str = field(default_factory=lambda: os.getenv("KOPIS_API_KEY", ""))
    kakao_key: str = field(default_factory=lambda: os.getenv("KAKAO_REST_API_KEY", ""))
    tmap_key: str = field(default_factory=lambda: os.getenv("TMAP_APP_KEY", ""))
    demo_mode: bool = field(default_factory=lambda: _bool("DEMO_MODE", True))
    replan_limit: int = field(default_factory=lambda: int(os.getenv("REPLAN_LIMIT", "3")))
    worker_retry_limit: int = field(default_factory=lambda: int(os.getenv("WORKER_RETRY_LIMIT", "2")))
    calendar_backend: str = field(default_factory=lambda: os.getenv("CALENDAR_BACKEND", "local"))
    db_path: str = field(default_factory=lambda: os.getenv("DB_PATH", "./data/duckchive.sqlite3"))
    # 로그인 토큰 서명 키. 운영에서는 반드시 환경변수로 바꾼다.
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY", "dev-only-duckchive-secret"))
    token_ttl_hours: int = field(default_factory=lambda: int(os.getenv("TOKEN_TTL_HOURS", "336")))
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
