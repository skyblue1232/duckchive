"""메인 Agent 실행 흐름 (F3005–F3011). LangGraph: analyze → plan → execute → judge → (replan → execute) → respond.

- analyze: 의도·조건 추출 (LLM + 규칙). 뽑지 못한 조건은 비워 두고 되묻는다.
- plan: Tool과 호출 순서를 계획 (Planner).
- execute: 계획대로 Worker가 Tool을 호출해 사실(facts)을 모은다. 이미 확보한 결과는 캐시로 재사용한다.
- judge: 이동·체류·마감을 코드로 계산해 제약 충족 여부를 판단한다.
- replan: 충족하지 못하면 줄일 미션을 골라 다시 계산한다. 상한(REPLAN_LIMIT) 도달 시 사유와 함께 멈춘다.
- respond: 판단 근거·제외 사유와 함께 최종 응답을 만든다.
"""
from __future__ import annotations

import re
import time
import uuid
from datetime import date, datetime, timedelta
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from ..config import settings
from ..domain import courses as course_repo
from ..domain import feasibility as feas
from ..domain import plans as plan_repo
from ..domain import routes
from ..events import bus as ev
from ..tools.base import FATAL
from . import llm, nlu, planner, responder
from .logging_agent import evaluate_events, logging_agent
from .memory import memory
from .worker import Task, Worker

NEEDS_COURSE = {"plan_before_show", "adjust_course", "check_next_week", "notice_qa"}
SLOTS = {"plan_before_show": ["visit_date", "entry_time", "start_time"],
         "adjust_course": ["visit_date", "entry_time", "start_time"],
         "check_next_week": ["visit_date"]}
SLOT_Q = {"visit_date": "방문일이 언제예요? (예: 이번 토요일, 11월 22일)",
          "entry_time": "공연 입장 마감은 몇 시예요? (예: 17:30 입장)",
          "start_time": "몇 시부터 움직일 수 있어요? (예: 12시부터)"}
TIME_RE, DATE_RE = re.compile(r"^\d{2}:\d{2}$"), re.compile(r"^\d{4}-\d{2}-\d{2}$")
INTENT_HELP = ("plan_before_show: 공연 전에 어디까지 갈 수 있는지 / adjust_course: 고정 미션을 두고 줄이기 / "
               "check_next_week: 다른 날짜에도 가능한지 / notice_qa: 촬영·특전·운영 규칙 질문 / "
               "live_replan: 현장 대기·소진 제보 / confirm_plan: 직전 제안 확정 / register_calendar: 캘린더 등록 / "
               "route_guide: 장소 사이·코스 이동 방법(도보/대중교통)과 시간 / nearby: 어떤 장소 근처 카페·맛집·볼거리 / "
               "trip_suggest: 지역 이름으로 하루 코스·여행 코스 제안 / smalltalk: 그 외")
TRAVEL = nlu.TRAVEL_INTENTS
TRAVEL_KEYS = ("origin", "destination", "anchor", "area", "category", "transport")
NOT_A_PLACE = {"현재위치", "내위치", "지금위치", "여기", "거기", "이곳", "현위치", "출발지", "도착지", "집근처"}  # GPS 는 쓰지 않는다


class S(TypedDict, total=False):
    message: str
    context: dict
    intent: str
    cond: dict
    clarification: dict | None
    course: dict | None
    plan_ctx: dict | None
    steps: dict
    facts: dict
    active_ids: list
    excluded: list
    dropped: list
    pinned: list
    replans: int
    judge: dict
    route: str
    forced_done: bool
    overrides: dict
    verified: bool
    response: dict
    turn: dict
    before: dict | None
    notes: list


def _valid_conditions(c: dict) -> dict:
    out = {}
    for k, v in (c or {}).items():
        if v in (None, "", [], "null"):
            continue
        if k == "visit_date" and not (isinstance(v, str) and DATE_RE.match(v)):
            continue
        if k in ("start_time", "entry_time") and not (isinstance(v, str) and TIME_RE.match(v)):
            continue
        if k in ("margin_min", "wait_min", "drop_count"):
            try:
                v = int(v)
            except (TypeError, ValueError):
                continue
        if k == "pin_keywords" and not isinstance(v, list):
            continue
        if k == "category" and v not in ("cafe", "food", "tour", "culture", "subway"):
            continue
        if k == "transport" and v not in ("walk", "transit"):
            continue
        if k in ("origin", "destination", "anchor", "area") and (
                not (isinstance(v, str) and 1 < len(v) <= 30) or re.sub(r"\s", "", v) in NOT_A_PLACE):
            continue
        out[k] = v
    return out


class Run:
    def __init__(self, session_id: str, message: str, context: dict, mode: str, worker_llm: bool, today: date) -> None:
        self.session_id, self.message, self.context = session_id, message, context or {}
        self.mode, self.worker_llm, self.today = mode, worker_llm, today
        self.run_id = "run-" + uuid.uuid4().hex[:10]
        self.em = ev.Emitter(session_id, self.run_id)
        self.counter = llm.LLMCounter()
        self.cache: dict = {}
        self.worker = Worker(self.em, self.cache, use_llm=(mode == "pw" and worker_llm), counter=self.counter)
        self._tid = 0
        self.turn: dict = {}

    def task(self, tool: str, args: dict, fixed: list[str], purpose: str = "") -> Task:
        self._tid += 1
        return Task(f"t{self._tid}", tool, args, fixed, purpose)

    # ---------------------------------------------------------------- analyze
    def n_analyze(self, s: S) -> dict:
        self.em.emit(ev.STEP_START, step="analyze")
        mem = memory.get(self.session_id)
        ctx = self.context
        plan = plan_repo.get_plan(ctx["plan_id"]) if ctx.get("plan_id") else (
            plan_repo.get_plan(mem["plan_id"]) if mem.get("plan_id") else None)
        course_id = ctx.get("course_id") or (plan or {}).get("course_id") or mem.get("course_id")
        artists = [c["artist"] for c in course_repo.list_courses()]
        rules = nlu.analyze_rules(self.message, self.today, bool(plan), bool(mem.get("proposal")), artists)
        intent, reason, source = rules["intent"], rules["reason"], "rule"
        conds = dict(rules["conditions"])
        lr = llm.chat_json(
            "너는 덕질 코스 플래너의 요청 분석 담당이다. 사용자 요청의 의도와 조건을 JSON으로만 답해라. "
            f"의도: {INTENT_HELP}. "
            '형식: {"intent":"...","reason":"한 문장","conditions":{"visit_date":"YYYY-MM-DD","start_time":"HH:MM","entry_time":"HH:MM",'
            '"margin_min":숫자,"wait_min":숫자,"pin_keywords":["포토존"],"drop_count":숫자,"concert_query":"아티스트","sold_out":true,'
            '"origin":"출발 장소","destination":"도착 장소","anchor":"기준 장소","area":"지역","category":"cafe|food|tour|culture|subway",'
            '"transport":"walk|transit"}}. '
            "요청에 없는 조건은 키를 빼라. 지어내지 마라.",
            str({"today": self.today.isoformat(), "message": self.message, "remembered": mem["conditions"],
                 "has_plan": bool(plan), "has_proposal": bool(mem.get("proposal"))}), self.counter, "analyze")
        if lr and lr.get("intent") in nlu.INTENTS:
            intent, reason, source = lr["intent"], str(lr.get("reason", ""))[:200], "llm"
            conds = {**_valid_conditions(lr.get("conditions") or {}), **conds}   # 규칙이 명시적으로 찾은 값이 우선
        # '다음 주' 상대 날짜는 기억된 방문일 기준
        base_date = (plan or {}).get("visit_date") or mem["conditions"].get("visit_date")
        if intent == "check_next_week" and base_date and re.search(r"다음\s*주|담\s*주", self.message) \
                and not re.search(r"[월화수목금토일]요일|\d월|\d{4}-", self.message):
            conds["visit_date"] = (date.fromisoformat(base_date) + timedelta(days=7)).isoformat()
        self.em.emit(ev.LLM_DECISION, decision="intent", value=intent, reason=reason, source=source)
        plan_defaults = {}
        if plan:
            plan_defaults = {k: v for k, v in {
                "visit_date": plan["visit_date"], "start_time": plan.get("start_time"),
                "entry_time": (plan.get("concert") or {}).get("entry_time"), "margin_min": plan.get("margin_min")}.items() if v}
        # 길찾기·주변·여행의 장소는 이번 말에서만 쓴다(지난 대화의 출발지가 섞이지 않게). 종류·이동수단은 이어 쓴다
        turn = {k: conds.get(k) for k in TRAVEL_KEYS if conds.get(k)}
        self.turn = {**{k: mem["conditions"].get(k) for k in ("category", "transport") if mem["conditions"].get(k)}, **turn}
        conds = {k: v for k, v in conds.items() if k not in ("origin", "destination", "anchor", "area")}
        changed = memory.update_conditions(self.session_id, conds)
        cond = {**plan_defaults, **mem["conditions"]}
        cond.setdefault("margin_min", 10)
        # 코스 결정
        if not course_id and cond.get("concert_query"):
            m = [c for c in course_repo.list_courses() if c["artist"] == cond["concert_query"]]
            course_id = m[0]["id"] if m else None
        course = course_repo.get_course(course_id) if course_id else None
        if course:
            mem["course_id"] = course["id"]
        clar = self._clarify(intent, cond, course, plan, mem)
        self.em.emit(ev.STEP_END, step="analyze", intent=intent, conditions=cond, changed=changed,
                     clarification=clar)
        route = "respond" if (clar or intent in ("smalltalk", "confirm_plan")) else "plan"
        return {"intent": intent, "cond": cond, "clarification": clar, "course": course, "plan_ctx": plan, "route": route,
                "replans": 0, "dropped": [], "excluded": [], "facts": {}, "overrides": {}, "notes": [],
                "forced_done": False, "verified": False, "turn": self.turn}

    def _clarify(self, intent, cond, course, plan, mem) -> dict | None:
        if intent in TRAVEL:
            return self._clarify_travel(intent, course)
        if intent in NEEDS_COURSE and not course:
            return {"missing": ["course"], "question": "어떤 코스로 도와드릴까요?",
                    "choices": [{"label": c["title"], "value": c["id"]} for c in course_repo.list_courses()
                                if c.get("performance_id") or c["category"] == "tour"][:4]}
        if intent == "confirm_plan" and not mem.get("proposal"):
            return {"missing": ["proposal"], "question": "확정할 코스 제안이 아직 없어요. 먼저 '공연 전에 어디까지 갈 수 있어?'처럼 물어봐 주세요.", "choices": []}
        if intent == "register_calendar" and not (plan or mem.get("plan_id")):
            return {"missing": ["plan"], "question": "캘린더에 등록할 확정된 계획이 없어요. 계획을 먼저 확정해 주세요.", "choices": []}
        if intent == "live_replan":
            if not plan:
                return {"missing": ["plan"], "question": "현장에서 다시 짜려면 담아 둔 계획이 필요해요. 내 일정에서 계획을 열고 물어봐 주세요.", "choices": []}
            if not (cond.get("wait_min") or cond.get("sold_out")):
                return {"missing": ["wait_min"], "question": "대기가 몇 분인지, 또는 특전이 소진됐는지 알려 주세요.", "choices": []}
        missing = [k for k in SLOTS.get(intent, []) if not cond.get(k)]
        if intent == "adjust_course" and mem.get("proposal"):
            missing = []
        if missing:
            return {"missing": missing, "question": " / ".join(SLOT_Q[k] for k in missing), "choices": []}
        return None

    def _clarify_travel(self, intent: str, course: dict | None) -> dict | None:
        t = self.turn
        places = [m for m in (course or {}).get("missions", [])
                  if m.get("lat") is not None or (m.get("place_name") or "").strip() not in routes.NON_PLACES]
        if intent == "route_guide":
            if (t.get("origin") and t.get("destination")) or (course and (len(places) >= 2 or (t.get("origin") and places))):
                return None
            if t.get("destination"):
                return {"missing": ["origin"], "question": f"어디서 출발해요? (예: 홍대입구역에서 {t['destination']}까지 어떻게 가?)",
                        "choices": []}
            return {"missing": ["route"], "question": "어디에서 어디까지 가는 길을 알려 드릴까요? (예: 합정역에서 롤링홀까지 어떻게 가?)",
                    "choices": []}
        if intent == "nearby" and not (t.get("anchor") or places):
            return {"missing": ["anchor"], "question": "어느 장소 근처를 찾아볼까요? (예: 롤링홀 근처 맛집)", "choices": []}
        if intent == "trip_suggest" and not t.get("area"):
            return {"missing": ["area"], "question": "어느 동네로 짜 드릴까요? (예: 성수 하루 코스, 부산 여행 코스)", "choices": []}
        return None

    # ------------------------------------------------------------------- plan
    def n_plan(self, s: S) -> dict:
        self.em.emit(ev.STEP_START, step="plan")
        if s["intent"] in TRAVEL:
            spec = planner.make_plan(s["intent"], s["cond"], False, self.counter)
            if spec["source"] == "llm":
                self.em.emit(ev.LLM_DECISION, decision="tool_selection", value=spec["steps"], reason=spec["reason"], source="llm")
            # 길찾기·여행은 거리·캐시에 따라 실제로 부를 Tool 이 달라진다 → 모두 '조건부(optional)'로 알린다
            self.em.emit(ev.PLAN_CREATED, steps=spec["steps"], source=spec["source"], reason=spec["reason"], fixed={},
                         optional=spec["steps"])
            self.em.emit(ev.AGENT_MESSAGE, sender="planner", to="worker", kind="task_list", steps=spec["steps"])
            self.em.emit(ev.STEP_END, step="plan", steps=spec["steps"], active=[], pinned=[])
            return {"steps": spec, "active_ids": [], "excluded": [], "pinned": [], "overrides": {}, "notes": []}
        course, cond, plan_ctx, intent = s["course"], s["cond"], s["plan_ctx"], s["intent"]
        mem = memory.get(self.session_id)
        perf_id = course.get("performance_id") or ((plan_ctx or {}).get("concert") or {}).get("performance_id")
        needs_search = bool(cond.get("concert_query")) and not perf_id
        spec = planner.make_plan(intent, cond, needs_search, self.counter)
        steps = spec["steps"]
        has_coords = any(m.get("lat") for m in course["missions"])
        if not perf_id and not needs_search:
            steps = [t for t in steps if not t.startswith("kopis_")]
        if not has_coords:
            steps = [t for t in steps if t not in ("tmap_walk_route", "kakao_search_places")]
        spec = {**spec, "steps": steps}
        if spec["source"] == "llm":
            self.em.emit(ev.LLM_DECISION, decision="tool_selection", value=steps, reason=spec["reason"], source="llm")
        self.em.emit(ev.PLAN_CREATED, steps=steps, source=spec["source"], reason=spec["reason"],
                     fixed={k: cond.get(k) for k in ("visit_date", "start_time", "entry_time", "margin_min") if cond.get(k)})
        self.em.emit(ev.AGENT_MESSAGE, sender="planner", to="worker", kind="task_list", steps=steps)
        # 활성 미션 결정
        ms = course["missions"]
        excluded = []
        vd = cond.get("visit_date")
        period = course.get("event_period")
        if vd and period and intent != "check_next_week":
            for m in ms:
                if m.get("event_bound") and not (period["start"] <= vd <= period["end"]):
                    excluded.append({"mission_id": m["id"], "title": m["title"],
                                     "reason": f"행사 기간({period['start'][5:]}~{period['end'][5:]})이 아니에요"})
        ex_ids = {e["mission_id"] for e in excluded}
        base_ids = [m["id"] for m in ms if m["id"] not in ex_ids]
        if plan_ctx and intent in ("live_replan",):
            states = plan_ctx.get("states", {})
            base_ids = [m["id"] for m in plan_ctx["missions"] if m.get("selected") and not states.get(m["id"], {}).get("done")]
        elif intent == "adjust_course" and mem.get("proposal"):
            base_ids = [i for i in mem["proposal"]["mission_ids"] if i not in ex_ids]
        elif plan_ctx and intent in ("plan_before_show", "adjust_course"):
            sel = [m["id"] for m in plan_ctx["missions"] if m.get("selected")]
            base_ids = [i for i in sel if i not in ex_ids] or base_ids
        pins = self._pins(cond, course, plan_ctx, mem)
        overrides, notes = {}, []
        cur = self.context.get("mission_id")
        if intent == "live_replan" and cond.get("sold_out") and cur in base_ids:
            cm = next(m for m in course["missions"] if m["id"] == cur)
            if cm.get("alt"):   # 원본에 등록된 대체 미션이 있을 때만 제안
                overrides[cur] = {"title": cm["alt"]["title"], "dwell_min": cm["alt"]["dwell_min"]}
                notes.append({"kind": "alt", "mission_id": cur, "title": cm["title"], "alt": cm["alt"]["title"],
                              "note": cm["alt"].get("note", "")})
            else:               # 대체가 없으면 지어내지 않고 보류
                base_ids = [i for i in base_ids if i != cur]
                notes.append({"kind": "held", "mission_id": cur, "title": cm["title"],
                              "reason": "특전이 소진됐고 원본에 등록된 대체 미션이 없어 보류했어요 (도감에 남겨 둬요)"})
        self.em.emit(ev.STEP_END, step="plan", steps=steps, active=base_ids, pinned=sorted(pins))
        return {"steps": spec, "active_ids": base_ids, "excluded": excluded, "pinned": sorted(pins),
                "overrides": overrides, "notes": notes}

    def _pins(self, cond, course, plan_ctx, mem) -> set:
        pins = set()
        for kw in cond.get("pin_keywords") or []:
            kind = nlu.kind_for_keyword(kw)
            for m in course["missions"]:
                if kw in m["title"] or (kind and m["kind"] == kind):
                    pins.add(m["id"])
        if plan_ctx and plan_ctx.get("pinned_mission_id"):
            pins.add(plan_ctx["pinned_mission_id"])
        if mem.get("proposal"):
            pins |= set(mem["proposal"].get("pinned") or []) if not cond.get("pin_keywords") else set()
        return pins

    # ---------------------------------------------------------------- execute
    def _run(self, task: Task, facts: dict) -> dict:
        r = self.worker.run(task)
        if r.get("change_request"):
            facts.setdefault("change_requests", []).append(r["change_request"])
        if not r["ok"]:
            facts.setdefault("tool_errors", [])
            e = {"tool": task.tool, "code": r["error"]["code"], "message": r["error"]["message"]}
            if e not in facts["tool_errors"]:
                facts["tool_errors"].append(e)
        if r.get("meta", {}).get("demo"):
            facts["demo"] = True
        return r

    @staticmethod
    def _norm(a: str | None) -> str:
        return re.sub(r"[\s,()]", "", a or "").replace("서울특별시", "서울")

    def _travel(self, s: S, facts: dict) -> dict:
        """길찾기·주변·여행 코스: domain.routes 를 Worker 경유 call 로 실행한다(이벤트·재시도·캐시 유지)."""
        intent, course, t = s["intent"], s["course"], s.get("turn") or {}

        def call(tool: str, args: dict, purpose: str) -> dict:
            # 장소 이름(query)만 Worker 가 고쳐 재시도할 수 있고, 좌표·카테고리·반경은 고정
            return self._run(self.task(tool, args, [k for k in args if k != "query"], purpose), facts)

        mode = t.get("transport") or "auto"
        if intent == "route_guide":
            if t.get("origin") and t.get("destination"):
                return {"kind": "p2p", **routes.place_to_place(t["origin"], t["destination"], mode, call)}
            origin = routes.geocode(t["origin"], None, call) if t.get("origin") else None
            return {"kind": "course", "course_id": course["id"], "course_title": course["title"],
                    "origin_missing": bool(t.get("origin") and not origin), **routes.course_route(course, mode, origin, call)}
        if intent == "nearby":
            anchor, label = None, None
            name = t.get("anchor")
            if name and name not in ("공연장", "코스", "거기", "여기"):
                anchor = routes.geocode(name, None, call)
            if not anchor and course:      # 코스의 마지막 장소 근처
                pts = [p for p in (routes.mission_point(m, call) for m in sorted(course["missions"], key=lambda x: -x["order"])) if p]
                if pts:
                    anchor, label = pts[0], f"코스 마지막 장소({pts[0]['name']})"
            if not anchor:
                return {"kind": "nearby", "error": "not_found", "missing": [name or "기준 장소"]}
            return {"kind": "nearby", "anchor_label": label or anchor["name"],
                    **routes.nearby(anchor, t.get("category") or "cafe", 800, call)}
        return {"kind": "trip", **routes.suggest_trip(t["area"], None, call)}

    def n_execute(self, s: S) -> dict:
        self.em.emit(ev.STEP_START, step="execute", replans=s.get("replans", 0))
        facts = s["facts"]
        if s["intent"] in TRAVEL:
            if "travel" not in facts:
                facts["travel"] = self._travel(s, facts)
            self.em.emit(ev.STEP_END, step="execute", tool_calls=self.worker.calls, cache_hits=self.worker.cache_hits,
                         reused_results=0)
            return {"facts": facts}
        steps, cond, course, intent = s["steps"]["steps"], s["cond"], s["course"], s["intent"]
        plan_ctx = s["plan_ctx"]
        vd = cond.get("visit_date")
        ms = {m["id"]: {**m, **s["overrides"].get(m["id"], {})} for m in course["missions"]}
        active = [ms[i] for i in sorted(s["active_ids"], key=lambda i: ms[i]["order"])]
        clar = None
        reused = 0
        # 공연 후보 → 상세
        perf_id = facts.get("perf_id") or course.get("performance_id") or ((plan_ctx or {}).get("concert") or {}).get("performance_id")
        if "kopis_search_performances" in steps and not perf_id and not facts.get("searched"):
            r = self._run(self.task("kopis_search_performances", {"date": vd, "keyword": cond.get("concert_query")},
                                    ["date", "keyword"], "공연 후보 확보"), facts)
            facts["searched"] = True
            if r["ok"]:
                ps = r["data"]["performances"]
                exact = [p for p in ps if cond.get("concert_query") and cond["concert_query"] in p["name"]]
                pick = exact or ps
                if len(pick) == 1:
                    perf_id = pick[0]["id"]
                else:
                    clar = {"missing": ["performance"], "question": "어느 공연을 말하는지 골라 주세요.",
                            "choices": [{"label": f"{p['name']} ({p['start']}~{p['end']})", "value": p["id"]} for p in pick[:4]]}
        facts["perf_id"] = perf_id
        if "kopis_get_performance_detail" in steps and perf_id and "detail" not in facts and not clar:
            r = self._run(self.task("kopis_get_performance_detail", {"performance_id": perf_id, "date": vd},
                                    ["performance_id", "date"], "회차·공연장 확인"), facts)
            if r["ok"]:
                facts["detail"] = r["data"]
        detail = facts.get("detail")
        venue = (detail or {}).get("venue") or {}
        if detail and (venue.get("lat") is None) and "kakao_search_places" in steps and not facts.get("venue_looked"):
            facts["venue_looked"] = True
            r = self._run(self.task("kakao_search_places", {"query": venue.get("name", "").replace(" (예시)", "")},
                                    [], "공연장 좌표 확인"), facts)
            if r["ok"]:
                p = r["data"]["places"][0]
                venue = {**venue, "lat": p["lat"], "lng": p["lng"], "address": venue.get("address") or p["address"]}
                facts["detail"]["venue"] = venue
        # 미션 장소 확인
        places = facts.setdefault("places", {})
        if "kakao_search_places" in steps:
            for m in active:
                if m["id"] in places:
                    reused += 1
                if m["id"] in places or not m.get("place_name") or m.get("lat") is None:
                    continue
                r = self._run(self.task("kakao_search_places", {"query": m["place_name"], "lat": m["lat"], "lng": m["lng"]},
                                        ["lat", "lng"], f"'{m['title']}' 장소 확인"), facts)
                verified, coords = False, {"lat": m["lat"], "lng": m["lng"]}
                if r["ok"]:
                    for p in r["data"]["places"]:
                        if m["address"] and self._norm(m["address"]) in self._norm(p.get("road_address") + " " + p.get("address") if p.get("road_address") else p.get("address")):
                            verified, coords = True, {"lat": p["lat"], "lng": p["lng"]}
                            break
                places[m["id"]] = {"verified": verified, **coords}
        # 캘린더 점유
        if "calendar_list_events" in steps and vd and "busy" not in facts:
            r = self._run(self.task("calendar_list_events", {"date": vd}, ["date"], "방문일 기존 일정 확인"), facts)
            facts["busy"] = []
            if r["ok"]:
                for e in r["data"]["events"]:
                    facts["busy"].append((plan_repo.hm_to_min(e["start_time"]), plan_repo.hm_to_min(e["end_time"]), e["title"]))
        # 보행 시간
        legs = facts.setdefault("legs", {})
        if "tmap_walk_route" in steps:
            pts = [(m["id"], places.get(m["id"], {}).get("lat", m.get("lat")), places.get(m["id"], {}).get("lng", m.get("lng")))
                   for m in active]
            pairs = list(zip(pts, pts[1:]))
            if pts and venue.get("lat") is not None:
                pairs.append((pts[-1], ("__venue__", venue["lat"], venue["lng"])))
            for (a, b) in pairs:
                key = f"{a[0]}>{b[0]}"
                if key in legs:
                    reused += 1
                if key in legs or None in (a[1], a[2], b[1], b[2]):
                    continue
                r = self._run(self.task("tmap_walk_route", {"from_lat": a[1], "from_lng": a[2], "to_lat": b[1], "to_lng": b[2]},
                                        ["from_lat", "from_lng", "to_lat", "to_lng"], "구간 도보 시간"), facts)
                legs[key] = {"minutes": r["data"]["minutes"], "source": r["data"]["source"]} if r["ok"] else None
        # 공지
        if "notice_search" in steps:
            self._gather_notices(s, facts, active)
        if "calendar_register_plan" in steps and "registered" not in facts:
            pid = (plan_ctx or {}).get("id") or memory.get(self.session_id).get("plan_id")
            r = self._run(self.task("calendar_register_plan", {"plan_id": pid}, ["plan_id"], "캘린더 등록"), facts)
            facts["registered"] = r
        self.worker.reused += reused
        self.em.emit(ev.STEP_END, step="execute", tool_calls=self.worker.calls, cache_hits=self.worker.cache_hits,
                     reused_results=reused)
        out: dict = {"facts": facts}
        if clar:
            out["clarification"] = clar
        return out

    def _gather_notices(self, s: S, facts: dict, active: list) -> None:
        course, cond, intent = s["course"], s["cond"], s["intent"]
        ev_id = course.get("event_id") or "NONE"
        if intent == "notice_qa":
            if "notice" in facts:
                return
            mid = self.context.get("mission_id")
            if not mid:
                kinds = [k for k in ("포토존", "방명록", "컵홀더", "특전") if k in self.message]
                for m in course["missions"]:
                    if any(k in m["title"] for k in kinds):
                        mid = m["id"]
                        break
            facts["notice_mission"] = mid
            args = {"query": self.message, "event_id": ev_id}
            if mid:
                args["mission_id"] = mid
            facts["notice"] = self._run(self.task("notice_search", args, ["event_id"], "공지 근거 검색"), facts)
        elif intent == "check_next_week":
            facts.setdefault("notice_by_mission", {})
            for m in course["missions"]:
                if m.get("event_bound") or m["id"] in facts["notice_by_mission"]:
                    continue
                facts["notice_by_mission"][m["id"]] = self._run(
                    self.task("notice_search", {"query": f"{m['title']} 운영 시간", "event_id": ev_id, "mission_id": m["id"]},
                              ["event_id", "mission_id"], "상시 장소 운영 확인"), facts)

    # ------------------------------------------------------------------ judge
    def _timeline(self, s: S, ids: list[str]) -> dict:
        facts, cond, course = s["facts"], s["cond"], s["course"]
        ms = {m["id"]: {**m, **s["overrides"].get(m["id"], {})} for m in course["missions"]}
        active = [ms[i] for i in sorted(ids, key=lambda i: ms[i]["order"])]
        legs_f = facts.get("legs", {})
        venue = (facts.get("detail") or {}).get("venue") or {}
        has_venue = venue.get("lat") is not None
        legs, srcs = [], set()
        for a, b in zip(active, active[1:]):
            both = all(places_xy(facts, x) for x in (a, b))
            if not both:
                legs.append(0)
                continue
            lg = legs_f.get(f"{a['id']}>{b['id']}")
            legs.append(lg["minutes"] if lg else None)
            if lg:
                srcs.add(lg["source"])
        final = None
        if active and has_venue and places_xy(facts, active[-1]):
            lg = legs_f.get(f"{active[-1]['id']}>__venue__")
            final = lg["minutes"] if lg else None
            if lg:
                srcs.add(lg["source"])
        elif active:
            final = 0
        start, entry = plan_repo.hm_to_min(cond.get("start_time")), plan_repo.hm_to_min(cond.get("entry_time"))
        if s["intent"] == "live_replan":
            start = plan_repo.hm_to_min(self._now_hm())
        entry = entry if entry is not None else plan_repo.hm_to_min((s["plan_ctx"] or {}).get("end_time"))
        notes = []
        if facts.get("busy"):
            start, entry, notes = feas.apply_busy(start, entry, facts["busy"])
        extra = {}
        cur = self.context.get("mission_id")
        if s["intent"] == "live_replan" and cond.get("wait_min") and cur in ids:
            extra[cur] = cond["wait_min"]
        tl = feas.build_timeline(active, start, legs, final, entry, cond.get("margin_min", 10), extra)
        tl["busy_notes"] = notes
        tl["sources"] = sorted(srcs)
        tl["start"] = plan_repo.min_to_hm(start)
        tl["entry"] = plan_repo.min_to_hm(entry)
        tl["move_min"] = sum(r["walk_before"] for r in tl["timeline"]) + (final or 0)
        tl["stay_min"] = sum(r["dwell"] for r in tl["timeline"])
        tl["mission_ids"] = [m["id"] for m in active]
        return tl

    def _now_hm(self) -> str:
        t = self.context.get("now_time")
        if t and TIME_RE.match(t):
            return t
        ts = nlu.find_times(self.message)
        if ts and re.search(r"지금|현재", self.message):
            return ts[0][0]
        return datetime.now().strftime("%H:%M")

    def n_judge(self, s: S) -> dict:
        self.em.emit(ev.STEP_START, step="judge")
        facts, intent, course, cond = s["facts"], s["intent"], s["course"], s["cond"]
        out: dict[str, Any] = {}
        if self.mode == "pw" and not s.get("verified"):     # 로깅 Agent의 검증 → Planner 재구성
            v = evaluate_events(self.em.collected, final=False)
            self.em.emit(ev.AGENT_MESSAGE, sender="logging_agent", to="planner", kind="verification", status=v["status"],
                         findings=[f["code"] for f in v["findings"]])
            out["verified"] = True
            if v["status"] == "anomaly":
                new = planner.rebuild_after_anomaly(s["steps"], v["findings"])
                self.em.emit(ev.PLAN_CREATED, steps=new["steps"], source="planner_rebuild", reason=new["reason"])
                out["steps"] = new
        if intent in ("notice_qa", "check_next_week", "register_calendar") or intent in TRAVEL:
            j = {"status": "done"}
            self.em.emit(ev.STEP_END, step="judge", status="done")
            return {**out, "judge": j, "route": "respond"}
        if facts.get("clarification") or s.get("clarification"):
            self.em.emit(ev.STEP_END, step="judge", status="clarify")
            return {**out, "judge": {"status": "clarify"}, "route": "respond"}
        errs = [e for e in facts.get("tool_errors", []) if e["tool"] in ("tmap_walk_route", "kopis_get_performance_detail")
                and e["code"] in FATAL]
        # 회차가 없는 날짜
        detail = facts.get("detail")
        if detail and detail.get("sessions") and not (detail.get("sessions_on_date") or {}).get("times") and cond.get("visit_date"):
            j = {"status": "no_session", "sessions": detail["sessions"]}
            self.em.emit(ev.STEP_END, step="judge", status="no_session")
            return {**out, "judge": j, "route": "respond"}
        ids = list(s["active_ids"])
        pinned = set(s.get("pinned", []))
        tl = self._timeline(s, ids)
        # 사용자가 요청한 만큼 먼저 줄이기 (재계획 횟수에 넣지 않음)
        if intent == "adjust_course" and not s.get("forced_done"):
            before = tl
            n = cond.get("drop_count") or 1
            dropped = list(s.get("dropped", []))
            cost = {r["mission_id"]: r["walk_before"] for r in tl["timeline"]}
            ms = {m["id"]: m for m in course["missions"]}
            cur = [ms[i] for i in ids]
            for _ in range(n):
                d = feas.next_drop(cur, pinned, cost)
                if not d:
                    break
                cur = [m for m in cur if m["id"] != d["id"]]
                dropped.append({"mission_id": d["id"], "title": d["title"], "reason": "요청에 따라 줄임 (고정 미션 제외, 시간 비용이 가장 큰 순)"})
            self.em.emit(ev.REPLAN, n=0, kind="user_requested_reduce", dropped=[d["mission_id"] for d in dropped])
            out.update({"before": before, "forced_done": True, "dropped": dropped, "active_ids": [m["id"] for m in cur],
                        "route": "execute"})
            self.em.emit(ev.STEP_END, step="judge", status="reduce")
            return out
        if tl["undetermined"] or errs:
            self.em.emit(ev.STEP_END, step="judge", status="hold", undetermined=tl["undetermined"])
            return {**out, "judge": {"status": "hold", "tl": tl, "errors": errs}, "route": "respond"}
        if not ids:
            self.em.emit(ev.STEP_END, step="judge", status="none")
            return {**out, "judge": {"status": "none", "tl": tl}, "route": "respond"}
        if tl["feasible"]:
            self.em.emit(ev.STEP_END, step="judge", status="ok", slack=tl["slack_min"], formula=tl["formula"])
            return {**out, "judge": {"status": "ok", "tl": tl}, "route": "respond"}
        # 충족 못함 → 재계획
        replans = s.get("replans", 0)
        cost = {r["mission_id"]: r["walk_before"] for r in tl["timeline"]}
        ms = {m["id"]: {**m, **s["overrides"].get(m["id"], {})} for m in course["missions"]}
        d = feas.next_drop([ms[i] for i in ids], pinned, cost)
        if replans >= settings.replan_limit:
            self.em.emit(ev.STEP_END, step="judge", status="limit", replans=replans)
            return {**out, "judge": {"status": "limit", "tl": tl}, "route": "respond"}
        if not d:
            self.em.emit(ev.STEP_END, step="judge", status="blocked")
            return {**out, "judge": {"status": "blocked", "tl": tl}, "route": "respond"}
        self.em.emit(ev.STEP_END, step="judge", status="infeasible", slack=tl["slack_min"], formula=tl["formula"])
        return {**out, "judge": {"status": "replan", "tl": tl, "drop": d}, "route": "replan"}

    def n_replan(self, s: S) -> dict:
        d = s["judge"]["drop"]
        n = s.get("replans", 0) + 1
        hits0 = self.worker.cache_hits
        self.em.emit(ev.STEP_START, step="replan", n=n)
        reason = f"{s['judge']['tl']['formula']} 보다 {abs(s['judge']['tl']['slack_min'])}분 모자라 '{d['title']}'을(를) 뺐어요"
        self.em.emit(ev.REPLAN, n=n, kind="infeasible", dropped=[d["id"]], reason=reason)
        self.em.emit(ev.AGENT_MESSAGE, sender="planner", to="worker", kind="replan", dropped=d["id"], n=n)
        dropped = s.get("dropped", []) + [{"mission_id": d["id"], "title": d["title"], "reason": "시간이 모자라 뺐어요 (" + reason + ")"}]
        self.em.emit(ev.STEP_END, step="replan", n=n, note="이미 확보한 장소·도보 결과는 다시 조회하지 않아요")
        return {"replans": n, "dropped": dropped, "active_ids": [i for i in s["active_ids"] if i != d["id"]]}

    # ---------------------------------------------------------------- respond
    def n_respond(self, s: S) -> dict:
        self.em.emit(ev.STEP_START, step="respond")
        resp = responder.build(self, s)
        self.em.emit(ev.STEP_END, step="respond", reply_len=len(resp["reply"]))
        return {"response": resp}


def places_xy(facts: dict, m: dict) -> bool:
    p = facts.get("places", {}).get(m["id"])
    return (p is not None and p.get("lat") is not None) or m.get("lat") is not None


def build_graph(run: Run):
    g = StateGraph(S)
    g.add_node("analyze", run.n_analyze)
    g.add_node("plan", run.n_plan)
    g.add_node("execute", run.n_execute)
    g.add_node("judge", run.n_judge)
    g.add_node("replan", run.n_replan)
    g.add_node("respond", run.n_respond)
    g.add_edge(START, "analyze")
    g.add_conditional_edges("analyze", lambda s: s["route"], {"plan": "plan", "respond": "respond"})
    g.add_edge("plan", "execute")
    g.add_edge("execute", "judge")
    g.add_conditional_edges("judge", lambda s: s.get("route", "respond"),
                            {"respond": "respond", "replan": "replan", "execute": "execute"})
    g.add_edge("replan", "execute")
    g.add_edge("respond", END)
    return g.compile()


def graph_structure() -> dict:
    run = Run("graph", "", {}, "pw", True, date.today())
    gg = build_graph(run).get_graph()
    return {"nodes": [n for n in gg.nodes if not n.startswith("__")],
            "edges": [{"from": e.source, "to": e.target, "conditional": e.conditional} for e in gg.edges]}


def chat(session_id: str, message: str, context: dict | None = None, mode: str = "pw", worker_llm: bool = True,
         today: date | None = None) -> dict:
    run = Run(session_id, message, context or {}, mode, worker_llm, today or date.today())
    t0 = time.perf_counter()
    run.em.emit(ev.RUN_START, message=message, mode=mode, worker_llm=worker_llm, context={k: v for k, v in run.context.items()})
    try:
        final = build_graph(run).invoke({"message": message, "context": run.context})
        resp = final["response"]
    except Exception:  # noqa: BLE001  NF3003: 서비스 전체가 중단되지 않게, 원본 오류는 노출하지 않는다
        import logging
        logging.getLogger("duckchive.engine").exception("run failed")
        run.em.emit(ev.AGENT_MESSAGE, sender="engine", to="user", kind="internal_error")
        resp = responder.error_response()
    elapsed = int((time.perf_counter() - t0) * 1000)
    resp["meta"] = {**resp.get("meta", {}), "run_id": run.run_id, "session_id": session_id, "mode": mode,
                    "worker_llm": worker_llm, "llm_calls": run.counter.calls, "llm_purposes": run.counter.purposes,
                    "tool_calls": run.worker.calls, "cache_hits": run.worker.cache_hits, "reused_results": run.worker.reused, "elapsed_ms": elapsed,
                    "llm_available": llm.available()}
    run.em.emit(ev.RUN_END, elapsed_ms=elapsed, intent=resp.get("intent"), replans=resp.get("replans", 0))
    v = logging_agent.get_verdict(run.run_id)
    resp["verdict"] = v
    resp["steps"] = [e.to_dict() for e in run.em.collected]
    memory.add_turn(session_id, message, resp["reply"][:200])
    return resp
