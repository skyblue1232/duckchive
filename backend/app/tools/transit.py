"""이동·주변 장소 Tool — 코스 동선과 여행 코스 제안에 쓴다.

- TMAP 대중교통 경로: POST https://apis.openapi.sk.com/transit/routes (appKey 헤더)
    body {startX: 출발 경도, startY: 출발 위도, endX, endY, count, lang: 0, format: "json"}
    응답 metaData.plan.itineraries[] — totalTime(초)·totalWalkTime·transferCount·fare.regular.totalFare·legs[]
    legs[] — mode(WALK/BUS/SUBWAY/EXPRESSBUS/TRAIN/AIRPLANE/FERRY)·sectionTime(초)·route·start.name·end.name
    출발·도착이 너무 가까우면 경로 대신 result.status(11 등)를 돌려준다 → NO_RESULT(too_close) 로 바꿔 도보로 넘긴다.
- 카카오 로컬 카테고리 검색: GET https://dapi.kakao.com/v2/local/search/category.json
    category_group_code(CE7 카페·FD6 음식점·AT4 관광명소·CT1 문화시설·SW8 지하철역), x(경도), y(위도), radius(m), sort=distance

키가 없거나 API가 실패하면 직선거리 기반 '예상' 값(meta.demo / source=estimate)으로 대신하고, 호출 쪽이 '예상'으로 표시한다.
"""
from __future__ import annotations

import math

from ..config import settings
from ..data import seed
from .base import INVALID_INPUT, KEY_MISSING, NO_RESULT, ToolSpec, fail, ok, registry
from .geo import haversine_m
from .http import request

CATEGORIES = {"cafe": ("CE7", "카페"), "food": ("FD6", "맛집"), "tour": ("AT4", "가볼 만한 곳"),
              "culture": ("CT1", "문화시설"), "subway": ("SW8", "지하철역")}
MODE_LABEL = {"WALK": "도보", "BUS": "버스", "SUBWAY": "지하철", "EXPRESSBUS": "고속버스", "TRAIN": "기차",
              "AIRPLANE": "비행기", "FERRY": "배"}
TOO_CLOSE_M = 700          # 이보다 가까우면 대중교통 대신 걷기
LONG_DISTANCE_M = 60_000   # 이보다 멀면 시내 대중교통 예상치를 내지 않는다


def _coords(*vals) -> list[float] | None:
    try:
        return [float(v) for v in vals]
    except (TypeError, ValueError):
        return None


def _route_label(mode: str, route: str | None) -> str:
    """'간선:273' → '버스 273', '수도권2호선' → '2호선'."""
    r = (route or "").strip()
    if mode == "BUS":
        return "버스 " + (r.split(":")[-1] if r else "")
    if mode == "SUBWAY":
        return r.replace("수도권", "").replace("부산", "부산 ") or "지하철"
    return MODE_LABEL.get(mode, mode) + (f" {r}" if r else "")


def estimate_transit(lat1, lng1, lat2, lng2) -> dict:
    """대중교통 예상: 직선거리 ×1.25, 기본 8분(걷기·대기) + km당 2분(도시철도 평균), 3km 넘으면 환승 여유 5분."""
    km = haversine_m(lat1, lng1, lat2, lng2) * 1.25 / 1000
    minutes = round(8 + km * 2.0 + (5 if km > 3 else 0))
    return {"minutes": minutes, "walk_min": 8, "transfers": 1 if km > 6 else 0, "fare": 1500 if km <= 10 else 1500 + math.ceil((km - 10) / 5) * 100,
            "distance_m": int(km * 1000), "legs": [{"mode": "TRANSIT", "label": "대중교통", "minutes": minutes, "from": "", "to": ""}],
            "source": "estimate"}


def transit_route(from_lat: float, from_lng: float, to_lat: float, to_lng: float) -> dict:
    c = _coords(from_lat, from_lng, to_lat, to_lng)
    if not c:
        return fail(INVALID_INPUT, "좌표는 숫자여야 해요.")
    dist = haversine_m(*c)
    if dist < TOO_CLOSE_M:
        return fail(NO_RESULT, "가까운 거리라 걸어가는 게 좋아요.", reason="too_close", final=True, distance_m=int(dist))
    if dist > LONG_DISTANCE_M:
        return fail(NO_RESULT, "도시 사이 장거리 이동은 기차·고속버스 예매 정보를 확인해 주세요.", reason="long_distance",
                    final=True, distance_m=int(dist))
    if not settings.tmap_key:
        if not settings.demo_mode:
            return fail(KEY_MISSING, "TMAP_APP_KEY가 설정되지 않았어요. 대중교통 경로를 확인할 수 없어요.")
        return ok(estimate_transit(*c), demo=True, note="직선거리로 계산한 예상 시간")
    body = {"startX": str(c[1]), "startY": str(c[0]), "endX": str(c[3]), "endY": str(c[2]),
            "count": 3, "lang": 0, "format": "json"}
    r, err = request("POST", "https://apis.openapi.sk.com/transit/routes", json=body,
                     headers={"appKey": settings.tmap_key, "accept": "application/json", "content-type": "application/json"})
    if err:
        return err
    data = r.json() or {}
    if data.get("result") and not data.get("metaData"):      # 경로 없음(너무 가까움 등)
        st = (data["result"] or {}).get("status")
        return fail(NO_RESULT, (data["result"] or {}).get("message") or "대중교통 경로를 찾지 못했어요.",
                    reason="too_close" if st == 11 else "no_route", final=st == 11)
    its = (((data.get("metaData") or {}).get("plan") or {}).get("itineraries")) or []
    if not its:
        return fail(NO_RESULT, "대중교통 경로를 찾지 못했어요.", reason="no_route")
    best = min(its, key=lambda it: it.get("totalTime") or 10 ** 9)
    legs = []
    for lg in best.get("legs") or []:
        mode = lg.get("mode", "")
        mins = max(1, round((lg.get("sectionTime") or 0) / 60))
        legs.append({"mode": mode, "label": _route_label(mode, lg.get("route")), "minutes": mins,
                     "from": (lg.get("start") or {}).get("name", ""), "to": (lg.get("end") or {}).get("name", "")})
    fare = (((best.get("fare") or {}).get("regular") or {}).get("totalFare"))
    return ok({"minutes": max(1, round((best.get("totalTime") or 0) / 60)),
               "walk_min": round((best.get("totalWalkTime") or 0) / 60), "transfers": best.get("transferCount", 0),
               "fare": fare, "distance_m": best.get("totalDistance"), "legs": legs, "source": "tmap"})


def category_search(lat: float, lng: float, category: str = "cafe", radius_m: int = 800, size: int = 6) -> dict:
    c = _coords(lat, lng)
    if not c:
        return fail(INVALID_INPUT, "좌표는 숫자여야 해요.")
    if category not in CATEGORIES:
        return fail(INVALID_INPUT, f"category 는 {', '.join(CATEGORIES)} 중 하나여야 해요.")
    code, label = CATEGORIES[category]
    radius_m = max(100, min(int(radius_m or 800), 20000))
    if not settings.kakao_key:
        if not settings.demo_mode:
            return fail(KEY_MISSING, "KAKAO_REST_API_KEY가 설정되지 않았어요.")
        hits = []
        for name, v in seed.PLACES.items():
            if v.get("cat") != code:
                continue
            d = haversine_m(c[0], c[1], v["lat"], v["lng"])
            if d <= radius_m:
                hits.append({"name": name, "address": v["address"], "lat": v["lat"], "lng": v["lng"],
                             "distance_m": int(d), "category": label, "url": None, "phone": None})
        hits.sort(key=lambda h: h["distance_m"])
        if not hits:
            return fail(NO_RESULT, f"반경 {radius_m}m 안에서 {label}을(를) 찾지 못했어요.")
        return ok({"places": hits[:size], "category": label}, demo=True)
    params = {"category_group_code": code, "x": c[1], "y": c[0], "radius": radius_m, "sort": "distance", "size": min(size, 15)}
    r, err = request("GET", "https://dapi.kakao.com/v2/local/search/category.json", params=params,
                     headers={"Authorization": f"KakaoAK {settings.kakao_key}"})
    if err:
        return err
    docs = (r.json() or {}).get("documents", [])
    if not docs:
        return fail(NO_RESULT, f"반경 {radius_m}m 안에서 {label}을(를) 찾지 못했어요.")
    return ok({"category": label, "places": [
        {"name": d["place_name"], "address": d.get("road_address_name") or d.get("address_name"),
         "lat": float(d["y"]), "lng": float(d["x"]), "distance_m": int(d.get("distance") or 0),
         "category": (d.get("category_name") or label).split(" > ")[-1], "url": d.get("place_url"),
         "phone": d.get("phone") or None} for d in docs]})


registry.register(ToolSpec(
    name="tmap_transit_route",
    description="두 장소 사이를 버스·지하철로 가는 방법과 시간·요금·환승 횟수를 확인할 때 쓴다. "
                "걸어서 가기엔 먼 코스 장소 사이 이동, '어떻게 가?' 같은 길찾기 질문에 쓴다. 너무 가까우면 도보 경로를 쓴다.",
    parameters={"type": "object", "properties": {
        "from_lat": {"type": "number"}, "from_lng": {"type": "number"},
        "to_lat": {"type": "number"}, "to_lng": {"type": "number"}},
        "required": ["from_lat", "from_lng", "to_lat", "to_lng"]},
    func=transit_route, kind="external", source="TMAP 대중교통 경로 API",
    required=["from_lat", "from_lng", "to_lat", "to_lng"]))

registry.register(ToolSpec(
    name="kakao_category_search",
    description="어떤 장소 근처의 카페·맛집·가볼 만한 곳·문화시설·지하철역을 거리순으로 찾을 때 쓴다. "
                "공연장 근처 밥집 추천이나 여행 코스에 넣을 장소 후보를 고를 때 쓴다.",
    parameters={"type": "object", "properties": {
        "lat": {"type": "number"}, "lng": {"type": "number"},
        "category": {"type": "string", "enum": list(CATEGORIES)},
        "radius_m": {"type": "integer", "description": "검색 반경(m), 기본 800"}},
        "required": ["lat", "lng", "category"]},
    func=category_search, kind="external", source="카카오 로컬 카테고리 검색 API",
    required=["lat", "lng", "category"]))
