"""Planner (F3006, F3021). 요청 처리에 필요한 Tool과 순서를 계획으로 구성한다.

LLM은 Tool 설명만 보고 '어떤 Tool을 어떤 순서로' 부를지 고른다. 코드는 그 선택을 검증해
필수 Tool이 빠졌거나 모르는 Tool이 있으면 규칙 계획으로 대체한다. 인자는 사용자 조건에서 코드가 채운다.
"""
from __future__ import annotations

import json

from ..tools import registry
from . import llm

# 의도별 규칙 계획: (필수 Tool 순서, 선택 Tool)
RULE_PLANS: dict[str, tuple[list[str], list[str]]] = {
    "plan_before_show": (["kopis_get_performance_detail", "tmap_walk_route"], ["kopis_search_performances",
                                                                               "kakao_search_places", "calendar_list_events"]),
    "adjust_course": (["kopis_get_performance_detail", "tmap_walk_route"], ["kopis_search_performances",
                                                                           "kakao_search_places", "calendar_list_events"]),
    "live_replan": (["tmap_walk_route"], ["calendar_list_events"]),
    "notice_qa": (["notice_search"], []),
    "check_next_week": (["notice_search"], []),
    "register_calendar": (["calendar_register_plan"], []),
    # 길찾기·주변·여행 코스 (카카오 로컬 + TMAP)
    "route_guide": (["kakao_search_places", "tmap_walk_route", "tmap_transit_route"], []),
    "nearby": (["kakao_search_places", "kakao_category_search"], []),
    "trip_suggest": (["kakao_search_places", "kakao_category_search", "tmap_walk_route", "tmap_transit_route"], []),
}
ORDER = ["kopis_search_performances", "kopis_get_performance_detail", "kakao_search_places", "kakao_category_search",
         "calendar_list_events", "tmap_walk_route", "tmap_transit_route", "notice_search", "calendar_register_plan"]


def rule_steps(intent: str, needs_search: bool) -> list[str]:
    req, opt = RULE_PLANS.get(intent, ([], []))
    steps = [s for s in ORDER if s in req or (s in opt and (s != "kopis_search_performances" or needs_search))]
    return steps


def make_plan(intent: str, cond: dict, needs_search: bool, counter: llm.LLMCounter | None) -> dict:
    """{'steps': [tool...], 'source': 'llm'|'rule', 'reason': str}. Tool이 필요 없으면 steps=[]."""
    if intent not in RULE_PLANS:
        return {"steps": [], "source": "rule", "reason": "부를 Tool이 없는 요청이라 계획 단계를 건너뜀"}
    base = rule_steps(intent, needs_search)
    req = [s for s in RULE_PLANS[intent][0]]
    if llm.available():
        allowed = [s for s in ORDER if s in base]
        specs = [registry.get(n).public() for n in allowed]
        sys = ("너는 덕질 코스 플래너의 계획 수립 담당이다. 아래 Tool 설명만 보고 요청 처리에 필요한 Tool을 호출 순서대로 고른다. "
               'JSON만 답해라: {"steps":["tool_name",...],"reason":"한 문장"}. 불필요한 Tool은 빼라.')
        r = llm.chat_json(sys, json.dumps({"intent": intent, "conditions": cond, "tools": specs}, ensure_ascii=False),
                          counter, "plan")
        if r and isinstance(r.get("steps"), list):
            steps = [s for s in r["steps"] if s in allowed]
            if all(q in steps for q in req):
                return {"steps": steps, "source": "llm", "reason": str(r.get("reason", ""))[:200]}
    return {"steps": base, "source": "rule", "reason": "의도별 기본 계획 사용"}


def rebuild_after_anomaly(plan: dict, findings: list[dict]) -> dict:
    """로깅 Agent가 이상으로 판단했을 때 작업 목록을 다시 구성한다: 반복·계획 밖 호출 원인이 된 Tool은 한 번만 남긴다."""
    seen, steps = set(), []
    for s in plan["steps"]:
        if s not in seen:
            seen.add(s)
            steps.append(s)
    return {**plan, "steps": steps, "source": "planner_rebuild",
            "reason": "이상 징후(" + ", ".join(f["code"] for f in findings) + ") 반영해 중복 호출 제거"}
