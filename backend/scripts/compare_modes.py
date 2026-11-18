"""구조 변경 전후 비교 (F3021): 단일 흐름 vs Planner·Worker, Worker LLM on/off.

실행: cd backend && .venv/Scripts/python scripts/compare_modes.py
각 요청마다 재계획 횟수, 요청당 LLM 호출 수, 응답 시간, 로깅 Agent 판정을 표로 출력한다.
"""
from __future__ import annotations

import io
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app import tools  # noqa: E402,F401
from app.agents import engine  # noqa: E402
from app.agents.logging_agent import logging_agent  # noqa: E402
from app.config import settings  # noqa: E402
from app.domain import courses  # noqa: E402
from app.events.bus import bus  # noqa: E402
from app.tools import notices  # noqa: E402

settings.db_path = str(Path(tempfile.mkdtemp()) / "cmp.sqlite3")
courses.seed_if_empty()
notices.ensure_index()
bus.clear()
logging_agent.attach(bus)

CASES = [
    ("한 번에 충족", "토요일 12시부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장"),
    ("재계획 성공", "토요일 15시 20분부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장"),
    ("상한 도달", "토요일 16시 50분부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장"),
    ("Tool 불필요", "안녕"),
]
CONFIGS = [("단일 흐름", "basic", False), ("P·W (Worker LLM 끔)", "pw", False), ("P·W (Worker LLM 켬)", "pw", True)]

print(f"| 요청 | 구성 | 판단 | 재계획 | Tool | LLM | 시간(ms) | 로깅 판정 |")
print("|---|---|---|---|---|---|---|---|")
for i, (name, msg) in enumerate(CASES):
    for cname, mode, wl in CONFIGS:
        r = engine.chat(f"cmp-{i}-{mode}-{wl}", msg, {"course_id": "course-saengka-3"}, mode, wl, date(2026, 11, 18))
        m = r["meta"]
        v = (r.get("verdict") or {}).get("verdict", {}).get("status", "-")
        print(f"| {name} | {cname} | {r.get('judgement', r['intent'])} | {r['replans']} | {m['tool_calls']} | {m['llm_calls']} | {m['elapsed_ms']} | {v} |")
if not settings.openai_api_key:
    print("\n(LLM 키가 없어 LLM 호출 수는 0입니다. 키를 넣으면 분석·계획·Worker 판단 호출이 집계됩니다.)")
