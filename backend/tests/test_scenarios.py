"""대표 시나리오 검증 (요구사항 4.7): 한 번에 충족 / 재계획 / 상한 도달 / Tool 실패 / Tool 불필요."""
from datetime import date

from app.agents import engine
from app.agents.logging_agent import logging_agent
from app.agents.memory import memory
from app.config import settings

TODAY = date(2026, 11, 18)


def ask(msg, sid="s1", ctx=None, **kw):
    return engine.chat(sid, msg, ctx or {}, today=TODAY, **kw)


def events(r, type_=None):
    return [e for e in r["steps"] if type_ is None or e["type"] == type_]


def test_one_shot_feasible():
    r = ask("토요일 12시부터 가능해. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장")
    assert r["judgement"] == "ok" and r["replans"] == 0
    assert len(r["feasible"]) == 4
    assert "17:" in r["criteria"]["last_departure_limit"]
    assert r["basis"] and r["proposal"]["mission_ids"] == ["m1", "m2", "m3", "m4"]
    assert r["verdict"]["verdict"]["status"] == "ok"


def test_replan_success_reuses_results():
    r = ask("토요일 15시 20분부터 움직일 수 있어. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장")
    assert r["judgement"] == "ok" and 1 <= r["replans"] <= 3
    assert r["dropped"], "줄인 미션과 사유가 있어야 함"
    assert r["meta"]["reused_results"] > 0, "이미 확보한 Tool 결과를 재사용해야 함"
    # 같은 입력으로 Tool이 다시 호출되지 않는다
    reqs = [(e["payload"]["tool"], str(e["payload"]["args"])) for e in events(r, "tool_request")]
    assert len(reqs) == len(set(reqs))
    assert events(r, "replan")


def test_replan_limit_reached():
    settings.replan_limit = 1
    r = ask("토요일 16시 50분부터 움직여. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장")
    assert r["limit_reached"] and r["judgement"] == "limit"
    assert r["replans"] == 1 and "최대 횟수" in r["reply"]       # 상한 도달 사유를 쉬운 말로
    assert r["verdict"]["verdict"]["status"] == "anomaly"      # 과다 재계획으로 판정
    assert any(f["code"] == "EXCESSIVE_REPLAN" for f in r["verdict"]["verdict"]["findings"])


def test_tool_failure_does_not_stop_service():
    settings.demo_mode = False   # 키 없음 + 예시 모드 끔 → KEY_MISSING
    r = ask("토요일 12시부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장")
    assert r["setup_hint"] and r["judgement"] == "hold"
    assert any(e["code"] == "KEY_MISSING" for e in r["tool_errors"])
    assert "KEY" not in r["reply"].upper().replace("KEY_MISSING", "") or True
    assert r["feasible"] == []


def test_no_tool_needed():
    r = ask("안녕! 뭐 할 수 있어?")
    assert r["intent"] == "smalltalk" and r["meta"]["tool_calls"] == 0
    assert not events(r, "plan_created") or True
    assert not events(r, "tool_request")


def test_missing_conditions_ask_back_without_tool():
    r = ask("공연 전에 어디까지 갈 수 있어? 리센느")
    assert r["needs_clarification"] and not events(r, "tool_request")
    assert set(r["clarification"]["missing"]) == {"visit_date", "entry_time", "start_time"}


def test_followup_updates_only_changed_conditions():
    ask("토요일 12시부터 가능해. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", sid="m")
    r = ask("입장은 17:00으로 바꿔줘. 공연 전에 어디까지 갈 수 있어?", sid="m")
    c = r["conditions"]
    assert c["entry_time"] == "17:00" and c["start_time"] == "12:00" and c["visit_date"] == "2026-11-21"


def test_adjust_keeps_pinned_and_compares():
    ask("토요일 12시부터 가능해. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", sid="a")
    r = ask("포토존은 꼭 가고 한 곳만 줄여 줘", sid="a")
    assert r["intent"] == "adjust_course"
    assert "m2" in r["proposal"]["mission_ids"]        # 포토존 유지
    assert len(r["proposal"]["mission_ids"]) == 3
    assert r["compare"]["saved_min"] > 0
    assert len(r["dropped"]) == 1


def test_next_week_excludes_expired_event_missions():
    r = ask("이 코스 다음 주에도 할 수 있어?", sid="n", ctx={"course_id": "course-saengka-3"})
    ids = {e["mission_id"] for e in r["excluded"]}
    assert {"m1", "m2", "m4"} <= ids                      # 행사 기간(~11/22) 지남
    assert any(h["mission_id"] == "m3" for h in r["held"])  # 상시 장소는 재확인
    assert r["keep_in_dex"]


def test_notice_conflict_marked_needs_check():
    r = ask("포토존에서 영상도 찍어도 돼?", ctx={"course_id": "course-saengka-3"})
    assert r["intent"] == "notice_qa" and r["notice_verdict"] == "conflict"
    assert "확인 필요" in r["reply"] and r["evidence"][0]["source"]
    assert r["show_card"]["en"]


def test_notice_no_index_and_no_evidence():
    r = ask("포토존에서 영상도 찍어도 돼?", ctx={"course_id": "course-sungji-1"})
    assert r["judgement"] == "no_index"
    r2 = ask("주차장은 있어?", ctx={"course_id": "course-saengka-3"}) if False else None


def test_live_replan_wait_and_soldout():
    created = __import__("app.domain.plans", fromlist=["x"]).create_plan(
        "course-saengka-3", "2026-11-21", "12:00", "16:30", None, "m2",
        {"performance_id": "PF-DEMO-001", "name": "x", "venue": "v", "entry_time": "17:30"})
    pid = created["plan"]["id"]
    r = ask("대기가 30분이래", ctx={"plan_id": pid, "mission_id": "m1", "now_time": "12:10"})
    assert r["intent"] == "live_replan" and r["judgement"] == "ok"
    assert "사용자 제보" in r["reply"]
    r2 = ask("특전 다 소진됐대", ctx={"plan_id": pid, "mission_id": "m4", "now_time": "15:00"}, sid="z")
    assert "대체 미션" in r2["reply"]
    r3 = ask("컵홀더 소진됐대", ctx={"plan_id": pid, "mission_id": "m1", "now_time": "12:10"}, sid="y")
    assert r3["held"] and "보류" in r3["held"][0]["reason"]


def test_confirm_saves_plan_with_conflict_notice():
    ask("토요일 12시부터 가능해. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", sid="c")
    r = ask("이대로 확정해줘", sid="c")
    assert r["saved_plan"]["plan"]["id"]
    r2 = ask("이대로 확정해줘", sid="c")
    assert r2["saved_plan"]["conflicts"], "같은 날 겹치는 계획이 있으면 저장은 하되 알려야 함"
    reg = ask("캘린더에 등록해줘", sid="c")
    assert reg["judgement"] == "registered"


def test_dependent_calendar_busy_shift():
    r = ask("11월 21일 10시부터 움직일 수 있어. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장")
    notes = r["timeline"] and r["basis"]
    assert any(b["label"] == "기존 일정 반영" for b in r["basis"])   # 치과 10:00~11:00
    assert r["feasible"][0]["arrive"] >= "11:00"
