import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
for k in ("OPENAI_API_KEY", "KOPIS_API_KEY", "KAKAO_REST_API_KEY", "TMAP_APP_KEY"):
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
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        settings.db_path = settings.db_path   # lifespan이 다시 seed/attach 하므로 그대로 둔다
        yield c
