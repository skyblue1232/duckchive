"""카카오 로컬 + TMAP 연동: 대중교통·주변 검색 Tool, 코스 동선, 길찾기·주변·여행 코스 의도, API 권한."""
from datetime import date

import pytest

from app.agents import engine, nlu
from app.config import settings
from app.domain import courses, routes
from app.tools import registry, transit

TODAY = date(2026, 11, 18)
HONGDAE = (37.5572, 126.9245)
SEONGSU = (37.5446, 127.0557)


def call_counter():
    calls = []

    def call(tool, args, purpose=""):
        calls.append(tool)
        return registry.call(tool, args)
    return call, calls


# ---- Tool: 키 없음(예상값) · 실패 코드 -------------------------------------------------

def test_transit_tool_estimate_and_failure_codes():
    r = registry.call("tmap_transit_route", {"from_lat": HONGDAE[0], "from_lng": HONGDAE[1], "to_lat": SEONGSU[0], "to_lng": SEONGSU[1]})
    assert r["ok"] and r["data"]["source"] == "estimate" and r["meta"]["demo"]
    assert 25 <= r["data"]["minutes"] <= 60 and r["data"]["fare"] >= 1500
    near = registry.call("tmap_transit_route", {"from_lat": 37.5521, "from_lng": 126.9217, "to_lat": 37.5530, "to_lng": 126.9205})
    assert not near["ok"] and near["error"]["code"] == "NO_RESULT" and near["meta"]["reason"] == "too_close" and near["meta"]["final"]
    far = registry.call("tmap_transit_route", {"from_lat": 37.55, "from_lng": 126.92, "to_lat": 35.15, "to_lng": 129.11})
    assert far["meta"]["reason"] == "long_distance"
    assert registry.call("tmap_transit_route", {"from_lat": "x", "from_lng": 1, "to_lat": 1, "to_lng": 1})["error"]["code"] == "INVALID_INPUT"
    settings.demo_mode = False
    assert registry.call("tmap_transit_route", {"from_lat": HONGDAE[0], "from_lng": HONGDAE[1], "to_lat": SEONGSU[0],
                                                "to_lng": SEONGSU[1]})["error"]["code"] == "KEY_MISSING"


def test_category_search_demo_sorted_by_distance():
    r = registry.call("kakao_category_search", {"lat": 37.5521, "lng": 126.9217, "category": "food"})
    ds = [p["distance_m"] for p in r["data"]["places"]]
    assert r["ok"] and ds == sorted(ds) and r["data"]["category"] == "맛집"
    assert registry.call("kakao_category_search", {"lat": 1, "lng": 1, "category": "pizza"})["error"]["code"] == "INVALID_INPUT"


# ---- Tool: 실제 API 응답 해석 (네트워크 대신 응답을 흉내 낸다) --------------------------------

class FakeResp:
    def __init__(self, data, status=200):
        self._d, self.status_code = data, status

    def json(self):
        return self._d


def test_transit_parses_tmap_response(monkeypatch):
    settings.tmap_key = "test-key"
    sample = {"metaData": {"plan": {"itineraries": [
        {"totalTime": 2400, "totalWalkTime": 420, "transferCount": 1, "totalDistance": 15000, "fare": {"regular": {"totalFare": 1550}},
         "legs": [{"mode": "WALK", "sectionTime": 240, "start": {"name": "출발지"}, "end": {"name": "홍대입구역"}},
                  {"mode": "SUBWAY", "sectionTime": 1500, "route": "수도권2호선", "start": {"name": "홍대입구"}, "end": {"name": "성수"}},
                  {"mode": "BUS", "sectionTime": 480, "route": "간선:273", "start": {"name": "성수역"}, "end": {"name": "도착"}}]},
        {"totalTime": 3600, "legs": []}]}}}
    seen = {}

    def fake(method, url, **kw):
        seen.update(url=url, body=kw.get("json"), headers=kw.get("headers"))
        return FakeResp(sample), None
    monkeypatch.setattr(transit, "request", fake)
    r = transit.transit_route(*HONGDAE, *SEONGSU)
    assert seen["url"].endswith("/transit/routes") and seen["headers"]["appKey"] == "test-key"
    assert seen["body"]["startX"] == str(HONGDAE[1]) and seen["body"]["startY"] == str(HONGDAE[0])   # X=경도, Y=위도
    d = r["data"]
    assert (d["minutes"], d["transfers"], d["fare"], d["source"]) == (40, 1, 1550, "tmap")
    assert [lg["label"] for lg in d["legs"]] == ["도보", "2호선", "버스 273"]
    # 출발·도착이 가까워 경로가 없을 때 (result.status 11)
    monkeypatch.setattr(transit, "request", lambda *a, **k: (FakeResp({"result": {"status": 11, "message": "가까움"}}), None))
    near = transit.transit_route(37.5521, 126.9217, 37.5590, 126.9300)
    assert near["error"]["code"] == "NO_RESULT" and near["meta"]["reason"] == "too_close"


def test_category_search_parses_kakao_response(monkeypatch):
    settings.kakao_key = "k"
    docs = {"documents": [{"place_name": "카페 A", "road_address_name": "서울 마포구 1", "x": "126.92", "y": "37.55",
                           "distance": "120", "category_name": "음식점 > 카페 > 커피전문점", "place_url": "http://place.map.kakao.com/1"}]}
    monkeypatch.setattr(transit, "request", lambda *a, **k: (FakeResp(docs), None))
    r = transit.category_search(37.55, 126.92, "cafe")
    p = r["data"]["places"][0]
    assert (p["name"], p["distance_m"], p["category"], p["lat"]) == ("카페 A", 120, "커피전문점", 37.55)


# ---- 코스 동선 · 캐시 -----------------------------------------------------------------

def test_course_route_walk_and_transit_with_cache():
    call, calls = call_counter()
    c = courses.get_course("course-hanroro-hongdae")
    r = routes.course_route(c, "auto", None, call)
    assert [lg["mode"] for lg in r["legs"]] == ["walk", "walk"] and r["total_min"] > 0 and r["estimated"]
    first = len(calls)
    r2 = routes.course_route(c, "auto", None, call)
    assert len(calls) == first and r2["legs"][0].get("cached")          # 같은 구간은 DB 캐시 재사용
    busan = routes.course_route(courses.get_course("course-bts-busan"), "transit", None, call)
    assert all(lg["mode"] == "transit" for lg in busan["legs"]) and busan["total_fare"] >= 3000
    origin = routes.geocode("홍대입구역", None, call)
    withstart = routes.course_route(c, "auto", origin, call)
    assert withstart["points"][0]["id"] == "origin" and len(withstart["legs"]) == 3


def test_geocode_missing_places_and_unresolved():
    call, _ = call_counter()
    course = {"missions": [{"id": "m1", "order": 1, "title": "a", "place_name": "합정역"},
                           {"id": "m2", "order": 2, "title": "b", "place_name": "없는장소쿠쿠"},
                           {"id": "m3", "order": 3, "title": "c", "place_name": "어디서나"},
                           {"id": "m4", "order": 4, "title": "d", "place_name": "롤링홀"}]}
    r = routes.course_route(course, "auto", None, call)
    assert r["unresolved"] == ["b"] and len(r["legs"]) == 1


def test_suggest_trip_orders_and_widens_radius():
    t = routes.suggest_trip("부산")
    assert len(t["stops"]) >= 3 and len(t["legs"]) == len(t["stops"]) - 1
    assert t["stops"][-1]["kind"] == "eat" or all(s["kind"] != "eat" for s in t["stops"])   # 맛집은 마지막
    assert routes.suggest_trip("없는동네쿠쿠").get("error") == "not_found"


# ---- 의도 분류 · Agent ----------------------------------------------------------------

@pytest.mark.parametrize("text,intent,keys", [
    ("홍대입구역에서 롤링홀까지 어떻게 가?", "route_guide", {"origin": "홍대입구역", "destination": "롤링홀"}),
    ("이 코스 대중교통으로 얼마나 걸려?", "route_guide", {"transport": "transit"}),
    ("롤링홀 근처 맛집 추천해줘", "nearby", {"anchor": "롤링홀", "category": "food"}),
    ("성수 하루 코스 짜줘", "trip_suggest", {"area": "성수"}),
    ("부산 여행 코스 추천해줘", "trip_suggest", {"area": "부산"}),
    ("토요일 12시부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", "plan_before_show", {}),
])
def test_travel_intents(text, intent, keys):
    r = nlu.analyze_rules(text, TODAY, False, False, ["리센느"])
    assert r["intent"] == intent
    assert {k: r["conditions"].get(k) for k in keys} == keys


def ask(msg, ctx=None, sid="tr"):
    return engine.chat(sid, msg, ctx or {}, today=TODAY)


def test_agent_route_place_to_place_and_course():
    r = ask("홍대입구역에서 성수역까지 어떻게 가?")
    assert r["intent"] == "route_guide" and "대중교통으로" in r["reply"] and r["route"]["legs"][0]["mode"] == "transit"
    assert r["verdict"]["verdict"]["status"] == "ok"
    tools = {e["payload"]["tool"] for e in r["steps"] if e["type"] == "tool_request"}
    assert {"kakao_search_places", "tmap_transit_route"} <= tools
    c = ask("이 코스 이동 동선 알려줘", {"course_id": "course-bts-busan"}, sid="tr2")
    assert c["intent"] == "route_guide" and "코스 이동은 총" in c["reply"] and len(c["route"]["legs"]) == 2


def test_agent_route_asks_origin_and_ignores_gps_words():
    r = ask("성수역으로 가려면?", sid="tr3")
    assert r["needs_clarification"] and "어디서 출발" in r["reply"]


def test_agent_nearby_and_trip_draft_saved_as_course(client):
    n = ask("롤링홀 근처 맛집 추천해줘", sid="tr4")
    assert n["intent"] == "nearby" and n["nearby"]["places"] and "롤링홀 근처 맛집" in n["reply"]
    t = ask("성수 하루 코스 짜줘", sid="tr5")
    d = t["trip_draft"]
    assert t["intent"] == "trip_suggest" and d["missions"] and all(m["lat"] for m in d["missions"])
    saved = client.post("/api/courses", json=d)          # 화면의 '도감에 코스로 저장'과 같은 요청
    assert saved.status_code == 201 and saved.json()["category"] == "course"


# ---- API 권한 -------------------------------------------------------------------------

def test_places_api_member_only(client, guest):
    for url in ["/api/places/search?q=합정역", "/api/courses/course-hanroro-hongdae/route", "/api/trips/suggest?area=성수",
                "/api/routes?from=홍대입구역&to=성수역"]:
        assert guest.get(url).status_code == 401, url
        assert client.get(url).status_code == 200, url
    r = client.get("/api/courses/course-hanroro-hongdae/route?mode=walk&origin=홍대입구역").json()
    assert r["points"][0]["name"] == "홍대입구역" and all(lg["mode"] in ("walk", "same") for lg in r["legs"])
    assert client.get("/api/courses/course-hanroro-hongdae/route?origin=없는장소쿠쿠").status_code == 404
    assert client.get("/api/places/search?q=없는장소쿠쿠").json()["places"] == []


@pytest.mark.parametrize("text,intent,key,val", [
    ("종로 갈만한 곳 추천해줘", "trip_suggest", "area", "종로"),
    ("을지로 놀거리 알려줘", "trip_suggest", "area", "을지로"),
    ("연남동 하루 일정 짜줘", "trip_suggest", "area", "연남동"),
    ("이번 주말 홍대 데이트 코스", "trip_suggest", "area", "홍대"),
    ("해운대 맛집 추천해줘", "nearby", "anchor", "해운대"),
    ("망원 카페 어디가 좋아?", "nearby", "anchor", "망원"),
])
def test_travel_intents_free_phrasing(text, intent, key, val):
    r = nlu.analyze_rules(text, TODAY, False, False, [])
    assert r["intent"] == intent and r["conditions"].get(key) == val
