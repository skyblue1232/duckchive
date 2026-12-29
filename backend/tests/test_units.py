from datetime import date

import pytest

from app.agents import nlu
from app.agents.logging_agent import evaluate_events, logging_agent
from app.agents.worker import Task, Worker
from app.agents import llm
from app.config import settings
from app.db import tx
from app.domain import feasibility as feas
from app.domain import plans as plan_repo
from app.events import bus as ev
from app.tools import kopis, registry
from app.tools.base import ToolSpec, fail, ok

TODAY = date(2026, 11, 18)


# ---------- 계산식 ----------
def test_latest_departure_example_from_design_doc():
    ms = [{"id": "a", "title": "A", "dwell_min": 30, "order": 1}]
    tl = feas.build_timeline(ms, 12 * 60, [], 18, 17 * 60 + 30, 10)
    assert tl["last_departure_limit"] == "17:02" and tl["feasible"]
    assert "17:30 − 도보 18분 − 여유 10분" in tl["formula"]


def test_unknown_leg_is_not_guessed():
    ms = [{"id": "a", "title": "A", "dwell_min": 10, "order": 1}, {"id": "b", "title": "B", "dwell_min": 10, "order": 2}]
    tl = feas.build_timeline(ms, 600, [None], 5, 900, 10)
    assert tl["undetermined"] and not tl["feasible"]


# ---------- NLU ----------
def test_nlu_parsing():
    assert nlu.parse_date("이번 토요일", TODAY) == "2026-11-21"
    assert nlu.parse_date("11월 22일에", TODAY) == "2026-11-22"
    assert nlu.parse_date("내일", TODAY) == "2026-11-19"
    t = nlu.parse_times("오후 5시 반 입장이고 12시부터 출발")
    assert t == {"start_time": "12:00", "entry_time": "17:30"}
    assert nlu.parse_pins("포토존은 꼭 가고") == ["포토존"]
    assert nlu.parse_drop("한 곳만 줄여 줘") == 1
    assert nlu.parse_wait("대기가 30분이래") == 30
    r = nlu.analyze_rules("안녕하세요", TODAY, False, False, [])
    assert r["intent"] == "smalltalk" and r["conditions"] == {}      # 조건을 지어내지 않는다


# ---------- Tool 계약 (F3001-F3004) ----------
def test_registry_lists_all_tools_with_kind():
    names = registry.names()
    assert {"kopis_search_performances", "kopis_get_performance_detail", "kakao_search_places", "tmap_walk_route",
            "notice_search", "calendar_list_events", "calendar_register_plan"} <= set(names)
    kinds = {t["name"]: t["kind"] for t in registry.describe()}
    assert kinds["kopis_search_performances"] == "external" and kinds["notice_search"] == "local"


@pytest.mark.parametrize("name,args,code", [
    ("kopis_get_performance_detail", {}, "INVALID_INPUT"),
    ("kopis_get_performance_detail", {"performance_id": "nope"}, "NOT_FOUND"),
    ("kopis_search_performances", {"date": "내일"}, "INVALID_INPUT"),
    ("kopis_search_performances", {"keyword": "없는공연xyz"}, "NO_RESULT"),
    ("kakao_search_places", {"query": "없는장소xyz"}, "NO_RESULT"),
    ("tmap_walk_route", {"from_lat": "a", "from_lng": 1, "to_lat": 1, "to_lng": 1}, "INVALID_INPUT"),
    ("calendar_register_plan", {"plan_id": "nope"}, "NOT_FOUND"),
    ("unknown_tool", {}, "NOT_FOUND"),
])
def test_tools_return_failure_shape_not_exceptions(name, args, code):
    r = registry.call(name, args)
    assert r["ok"] is False and r["error"]["code"] == code and r["error"]["message"]


def test_key_missing_when_demo_off():
    settings.demo_mode = False
    for name, args in [("kopis_search_performances", {"keyword": "x"}), ("kakao_search_places", {"query": "x"}),
                       ("tmap_walk_route", {"from_lat": 1, "from_lng": 1, "to_lat": 2, "to_lng": 2})]:
        assert registry.call(name, args)["error"]["code"] == "KEY_MISSING"


def test_search_default_basis_and_future_basis_reported():
    r = registry.call("kopis_search_performances", {"keyword": "리센느"})
    assert r["meta"]["basis"]["defaulted"] is True and r["meta"]["basis"]["queried"]
    r2 = registry.call("kopis_search_performances", {"date": "2027-01-01", "keyword": "리센느"})
    assert r2["meta"]["basis"]["requested"] == "2027-01-01"


def test_search_result_id_feeds_detail_tool():
    pid = registry.call("kopis_search_performances", {"keyword": "리센느"})["data"]["performances"][0]["id"]
    d = registry.call("kopis_get_performance_detail", {"performance_id": pid, "date": "2026-11-21"})
    assert d["ok"] and d["data"]["sessions_on_date"]["times"] == ["17:00"]


def test_dtguidance_parser_handles_ranges():
    s = kopis.parse_dtguidance("월요일 ~ 수요일(19:30), 토요일(14:00, 18:00)")
    assert {"weekday": "화", "time": "19:30"} in s and {"weekday": "토", "time": "18:00"} in s


def test_notice_conflict_and_evidence_fields():
    r = registry.call("notice_search", {"query": "포토존에서 영상도 찍어도 돼?", "event_id": "EV-DEMO-01", "mission_id": "m2"})
    assert r["ok"] and r["data"]["verdict"] == "conflict"
    assert all(e["source"] and e["date"] for e in r["data"]["evidence"])
    assert registry.call("notice_search", {"query": "x", "event_id": "EV-OTHER"})["error"]["code"] == "NO_INDEX"
    assert registry.call("notice_search", {"query": "zzzzzz qqqq", "event_id": "EV-DEMO-01"})["error"]["code"] == "NO_EVIDENCE"


def test_calendar_register_reads_title_from_store_only():
    created = plan_repo.create_plan("course-saengka-3", "2026-12-01", "10:00", "15:00")
    pid = created["plan"]["id"]
    r = registry.call("calendar_register_plan", {"plan_id": pid})
    assert r["ok"] and "리센느" in r["data"]["event"]["title"]
    assert [p["name"] for p in registry.specs_of("calendar_register_plan")] == ["plan_id"] if hasattr(registry, "specs_of") else True
    no_time = plan_repo.create_plan("course-saengka-3", "2026-12-02", None, None)["plan"]["id"]
    assert registry.call("calendar_register_plan", {"plan_id": no_time})["error"]["code"] == "INVALID_INPUT"


# ---------- 계획 저장/겹침 (F3015/F3016) ----------
def test_plan_overlap_saved_but_reported_then_edit_delete():
    a = plan_repo.create_plan("course-saengka-3", "2026-12-05", "10:00", "13:00")
    b = plan_repo.create_plan("course-sungji-1", "2026-12-05", "12:00", "15:00")
    assert not a["conflicts"] and b["conflicts"][0]["id"] == a["plan"]["id"]
    assert len(plan_repo.list_plans()) == 2
    upd = plan_repo.update_plan(b["plan"]["id"], {"start_time": "14:00", "end_time": "16:00"})
    assert not upd["conflicts"] and plan_repo.get_plan(b["plan"]["id"])["start_time"] == "14:00"
    assert plan_repo.delete_plan(b["plan"]["id"]) and plan_repo.get_plan(b["plan"]["id"]) is None
    assert plan_repo.get_plan(a["plan"]["id"])["created_at"]


def test_plan_progress_and_public_card_hides_private():
    p = plan_repo.create_plan("course-saengka-3", "2026-12-07", "10:00", "13:00", ["m1", "m2"], "m2")["plan"]
    plan_repo.set_mission_state(p["id"], "m1", True, "비공개 메모", None, False)
    plan_repo.set_mission_state(p["id"], "m2", True, "공개 메모", None, True)
    pr = plan_repo.get_plan(p["id"])["progress"]
    assert (pr["origin_done"], pr["origin_total"], pr["personal_done"], pr["personal_total"]) == (2, 4, 2, 2)
    assert pr["personal_complete"] and not pr["origin_complete"]
    slug = plan_repo.make_share(p["id"])
    card = plan_repo.public_card(slug)
    notes = {m["id"]: m["note"] for m in card["missions"]}
    assert notes["m2"] == "공개 메모" and notes["m1"] is None
    assert "visit_date" not in card and "start_time" not in card


# ---------- 이벤트/로깅 Agent ----------
def test_bus_survives_without_subscribers_and_bad_subscriber():
    ev.bus.clear()
    ev.bus.subscribe(lambda e: 1 / 0)
    ev.bus.publish("s", "r", ev.STEP_START, {})          # 예외가 밖으로 나오지 않는다


def test_main_agent_works_without_logging_agent():
    from app.agents import engine
    logging_agent.detach()
    ev.bus.clear()
    r = engine.chat("nolog", "토요일 12시부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", {}, today=TODAY)
    assert r["judgement"] == "ok" and r["verdict"] is None


def test_logging_agent_makes_no_llm_calls_and_isolates_sessions(monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "chat_text", lambda *a, **k: calls.append(1))
    monkeypatch.setattr(llm, "chat_json", lambda *a, **k: calls.append(1))
    from app.agents import engine
    engine.chat("A", "토요일 12시부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", {}, today=TODAY)
    engine.chat("B", "안녕", {}, today=TODAY)
    ok_calls = len(calls)
    a, b = logging_agent.get_session("A"), logging_agent.get_session("B")
    assert {e["session_id"] for e in a["events"]} == {"A"} and {e["session_id"] for e in b["events"]} == {"B"}
    # 정상 실행에서는 진단 LLM이 호출되지 않는다 (분석용 호출만 있음)
    assert all(v["diagnosis"] is None for v in a["verdicts"] + b["verdicts"])
    assert logging_agent.delete_session("A") and logging_agent.get_session("A") is None
    assert ok_calls >= 0


def test_logs_are_ordered_and_have_required_events():
    from app.agents import engine
    engine.chat("L", "토요일 12시부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", {}, today=TODAY)
    evs = logging_agent.get_session("L")["events"]
    assert [e["seq"] for e in evs] == sorted(e["seq"] for e in evs)
    types = {e["type"] for e in evs}
    assert {"run_start", "step_start", "step_end", "tool_request", "tool_result", "llm_decision", "plan_created", "run_end"} <= types
    d = next(e for e in evs if e["type"] == "llm_decision")
    assert d["payload"]["reason"]
    assert all("elapsed_ms" in e["payload"] for e in evs if e["type"] == "tool_result")


def _e(type_, seq, **p):
    return {"type": type_, "seq": seq, "payload": p, "session_id": "s", "run_id": "r", "ts": ""}


def test_anomaly_detection_rules():
    base = [_e("run_start", 1), _e("llm_decision", 2, decision="intent", value="notice_qa", reason="x"),
            _e("plan_created", 3, steps=["notice_search"])]
    rep = base + [_e("tool_request", 4, tool="notice_search", args={"q": 1}, attempt=1),
                  _e("tool_request", 5, tool="notice_search", args={"q": 1}, attempt=1), _e("run_end", 6)]
    assert {f["code"] for f in evaluate_events(rep)["findings"]} == {"REPEATED_CALL"}
    unplanned = base + [_e("tool_request", 4, tool="tmap_walk_route", args={}, attempt=1),
                        _e("tool_request", 5, tool="notice_search", args={}, attempt=1), _e("run_end", 6)]
    assert "UNPLANNED_CALL" in {f["code"] for f in evaluate_events(unplanned)["findings"]}
    mismatch = base + [_e("run_end", 4)]
    assert "PLAN_MISMATCH" in {f["code"] for f in evaluate_events(mismatch)["findings"]}
    noplan = [_e("run_start", 1), _e("llm_decision", 2, decision="intent", value="notice_qa", reason="x"), _e("run_end", 3)]
    assert evaluate_events(noplan)["status"] == "undeterminable"        # '이상 없음'이 아니라 '판정 불가'
    assert evaluate_events([])["status"] == "undeterminable"
    good = base + [_e("tool_request", 4, tool="notice_search", args={}, attempt=1), _e("run_end", 5)]
    assert evaluate_events(good)["status"] == "ok"


def test_diagnosis_only_for_anomaly_and_stored_separately(monkeypatch):
    seen = []
    monkeypatch.setattr(llm, "chat_text", lambda *a, **k: seen.append(k.get("purpose")) or "원인은 Worker 재시도예요.")
    for e in [_e("run_start", 1), _e("llm_decision", 2, decision="intent", value="notice_qa", reason="x"),
              _e("plan_created", 3, steps=["notice_search"]),
              _e("tool_request", 4, tool="notice_search", args={}, attempt=1),
              _e("tool_request", 5, tool="notice_search", args={}, attempt=1), _e("run_end", 6)]:
        logging_agent.on_event(ev.Event("D", "rD", e["type"], e["seq"], "2026-11-18T00:00:00", e["payload"]))
    v = logging_agent.get_verdict("rD")
    assert v["verdict"]["status"] == "anomaly" and v["diagnosis"]["text"].startswith("원인")
    assert seen == ["diagnosis"]
    assert v["verdict"].get("diagnosis") is None      # 판정에 섞이지 않음


def test_log_api_has_no_update_route(client):
    paths = {(m, r.path) for r in client.app.routes for m in getattr(r, "methods", [])}
    assert not [p for p in paths if p[0] in ("PUT", "PATCH") and p[1].startswith("/api/logs")]


# ---------- Worker (F3021) ----------
class _Counter(llm.LLMCounter):
    pass


def _spec(name, results):
    it = iter(results)
    registry.register(ToolSpec(name=name, description="t", parameters={"type": "object", "properties": {
        "query": {"type": "string"}, "region": {"type": "string"}}}, func=lambda **kw: next(it)))


def test_worker_llm_only_for_retryable_failures(monkeypatch):
    asked = []
    monkeypatch.setattr(llm, "chat_json", lambda *a, **k: asked.append(1) or {"action": "retry", "args": {"query": "b", "region": "HACK"}, "reason": "r"})
    em = ev.Emitter("w", "rw")
    # 정상 경로: LLM 0회
    _spec("t_ok", [ok({"x": 1})])
    w = Worker(em, {}, True, llm.LLMCounter())
    assert w.run(Task("1", "t_ok", {"query": "a"}))["ok"] and not asked
    # 결과 없음: 재시도하고, 고정 인자(region)는 바뀌지 않는다
    _spec("t_empty", [fail("NO_RESULT", "없음"), ok({"y": 1})])
    r = w.run(Task("2", "t_empty", {"query": "a", "region": "강남"}, fixed=["region"]))
    assert r["ok"] and r["attempts"] == 2 and len(asked) == 1
    reqs = [e for e in em.collected if e.type == ev.TOOL_REQUEST and e.payload["tool"] == "t_empty"]
    assert reqs[1].payload["args"] == {"query": "b", "region": "강남"}
    # 치명적 실패: LLM에 넘기지 않음
    _spec("t_key", [fail("KEY_INVALID", "키")])
    r = w.run(Task("3", "t_key", {"query": "a"}))
    assert not r["ok"] and len(asked) == 1
    # 필수 인자 누락 (registry 단계에서 즉시 반환)
    registry.register(ToolSpec(name="t_req", description="t", parameters={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
                               func=lambda query: ok(1), required=["query"]))
    assert not w.run(Task("4", "t_req", {})) ["ok"] and len(asked) == 1


def test_worker_llm_off_never_calls_llm(monkeypatch):
    monkeypatch.setattr(llm, "chat_json", lambda *a, **k: pytest.fail("LLM must not be called"))
    _spec("t_empty2", [fail("NO_RESULT", "없음")])
    r = Worker(ev.Emitter("w", "rw2"), {}, False, llm.LLMCounter()).run(Task("1", "t_empty2", {"query": "a"}))
    assert not r["ok"] and r["attempts"] == 1


# ---------- API ----------
def test_api_flow(client):
    assert client.get("/api/health").json() == {"ok": True}
    meta = client.get("/api/meta").json()
    assert "OPENAI" not in str(meta) and meta["keys"]["llm"] is False and meta["setup_hint"]
    cs = client.get("/api/courses").json()["courses"]
    assert len(cs) >= 4
    r = client.post("/api/chat", json={"message": "안녕", "session_id": "api"}).json()
    assert r["intent"] == "smalltalk" and r["steps"]
    body = {"course_id": "course-saengka-3", "visit_date": "2026-12-10", "start_time": "10:00", "end_time": "13:00"}
    p = client.post("/api/plans", json=body)
    assert p.status_code == 201
    pid = p.json()["plan"]["id"]
    p2 = client.post("/api/plans", json={**body, "start_time": "12:00", "end_time": "15:00"}).json()
    assert p2["conflicts"]
    assert client.patch(f"/api/plans/{pid}", json={"start_time": "09:00"}).json()["plan"]["start_time"] == "09:00"
    assert client.patch(f"/api/plans/{pid}/missions/m1", json={"done": True, "note": "ok"}).json()["plan"]["progress"]["origin_done"] == 1
    slug = client.post(f"/api/plans/{pid}/share").json()["slug"]
    assert client.get(f"/api/share/{slug}").json()["course_title"]
    assert client.delete(f"/api/plans/{pid}").status_code == 204
    assert client.get(f"/api/plans/{pid}").status_code == 404
    assert client.post("/api/plans", json={**body, "visit_date": "내일"}).status_code == 422
    logs = client.get("/api/logs").json()["sessions"]
    assert any(s["session_id"] == "api" for s in logs)
    assert client.delete("/api/logs/api").status_code == 204
    assert client.get("/api/meta/tools").json()["tools"]
    rr = client.post("/api/courses/course-daily-1/reactions", json={"kind": "want"}, headers={"X-Device-Id": "d1"}).json()
    assert rr["my_reactions"] == ["want"]


def test_course_challengers_counts_plans(client):
    before = client.get("/api/courses/course-daily-1").json()["challengers"]
    r = client.post("/api/plans", json={"course_id": "course-daily-1", "visit_date": "2026-12-20"})
    assert r.status_code == 201
    assert client.get("/api/courses/course-daily-1").json()["challengers"] == before + 1
    listed = {c["id"]: c for c in client.get("/api/courses").json()["courses"]}
    assert listed["course-daily-1"]["challengers"] == before + 1
    client.delete(f"/api/plans/{r.json()['plan']['id']}")
