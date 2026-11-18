import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
for k in ("GMS_KEY", "OPENAI_API_KEY", "KOPIS_API_KEY", "KAKAO_REST_API_KEY", "TMAP_APP_KEY"):
    os.environ[k] = ""
os.environ["DEMO_MODE"] = "true"

import pytest  # noqa: E402

from app import tools  # noqa: E402,F401
from app.agents.logging_agent import logging_agent  # noqa: E402
from app.agents.memory import memory  # noqa: E402
from app.config import settings  # noqa: E402
from app.domain import courses  # noqa: E402
from app.events.bus import bus  # noqa: E402
from app.tools import notices  # noqa: E402


@pytest.fixture(autouse=True)
def fresh(tmp_path):
    settings.openai_api_key = settings.kopis_key = settings.kakao_key = settings.tmap_key = ""
    settings.demo_mode = True
    settings.replan_limit = 3
    settings.member_only = True
    settings.chat_per_hour = 60
    settings.db_path = str(tmp_path / "t.sqlite3")
    courses.seed_if_empty()
    notices.ensure_index()
    memory.clear()
    bus.clear()
    logging_agent.attach(bus)
    yield
    bus.clear()


@pytest.fixture
def client():
    """기본은 '회원' 클라이언트(예시 회원 토큰). 게스트 동작은 guest 픽스처로 확인한다."""
    from fastapi.testclient import TestClient
    from app.community.auth import issue_token, reset_quota
    from app.main import app
    reset_quota()
    with TestClient(app) as c:
        c.headers["Authorization"] = "Bearer " + issue_token("u-new")
        yield c


@pytest.fixture
def guest():
    from fastapi.testclient import TestClient
    from app.community.auth import reset_quota
    from app.main import app
    reset_quota()
    with TestClient(app) as c:
        yield c
