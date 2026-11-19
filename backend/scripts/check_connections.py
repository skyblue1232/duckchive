"""기획 검증 (2.7): 외부 API 3종 + LLM 연결을 한 번씩 호출해 어느 단계 문제인지 출력한다.

실행: cd backend && .venv/Scripts/python scripts/check_connections.py
키는 backend/.env 에서 읽으며 값은 출력하지 않는다. DEMO_MODE 는 이 점검에서 강제로 끈다(실제 호출 확인).
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app import tools  # noqa: E402,F401
from app.agents import llm  # noqa: E402
from app.config import settings  # noqa: E402
from app.tools import registry  # noqa: E402

settings.demo_mode = False


def show(label: str, res: dict) -> None:
    if res["ok"]:
        print(f"[OK ] {label}: 응답 수신 ({res.get('meta', {}).get('elapsed_ms')}ms)")
    else:
        e = res["error"]
        print(f"[FAIL] {label}: {e['code']} — {e['message']}")


show("KOPIS 공연 목록", registry.call("kopis_search_performances", {"keyword": "콘서트"}))
show("카카오 로컬 키워드 검색", registry.call("kakao_search_places", {"query": "올림픽공원"}))
show("TMAP 보행자 경로", registry.call("tmap_walk_route", {"from_lat": 37.5100, "from_lng": 127.1100, "to_lat": 37.5205, "to_lng": 127.1270}))
show("카카오 로컬 카테고리(카페) 검색", registry.call("kakao_category_search", {"lat": 37.5521, "lng": 126.9217, "category": "cafe"}))
r = registry.call("tmap_transit_route", {"from_lat": 37.5572, "from_lng": 126.9245, "to_lat": 37.5446, "to_lng": 127.0557})
show("TMAP 대중교통 경로 (홍대입구역 → 성수역)", r)
if r["ok"]:
    d = r["data"]
    print(f"      {d['minutes']}분 · 환승 {d['transfers']}번 · {d.get('fare')}원 · " + " → ".join(lg["label"] for lg in d["legs"]))
elif r["error"]["code"] == "KEY_INVALID":
    print("      대중교통 API 는 TMAP 에서 별도로 '대중교통' 상품 사용 신청이 필요할 수 있어요. 그 전까지는 직선거리 예상값으로 동작해요.")

if llm.available():
    out = llm.select_tools("Tool 설명만 보고 필요한 Tool을 호출해라.", "포토존에서 영상도 찍어도 돼? (행사 EV-DEMO-01)",
                           [registry.get("notice_search").openai(), registry.get("tmap_walk_route").openai()])
    print("[OK ] LLM 연결 / Tool 선택:" if out is not None else "[FAIL] LLM 호출 실패 (키·접속 주소 확인)", [c["name"] for c in out or []])
else:
    print("[SKIP] OPENAI_API_KEY 없음 — LLM 점검 생략")
