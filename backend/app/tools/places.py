"""카카오 로컬 API(F3004 보조 정보)와 TMAP 보행자 경로 Tool.

- 카카오 로컬 키워드 검색: GET https://dapi.kakao.com/v2/local/search/keyword.json (Authorization: KakaoAK {REST_KEY})
- TMAP 보행자 경로: POST https://apis.openapi.sk.com/tmap/routes/pedestrian?version=1 (appKey 헤더)
장소 검색은 '어떤 행사가 열리는지'를 알려 주지 않는다. 이름이 같다는 이유로 행사와 묶지 않는다.
"""
from __future__ import annotations

from ..config import settings
from ..data import seed
from .base import INVALID_INPUT, KEY_MISSING, NO_RESULT, ToolSpec, fail, ok, registry
from .geo import estimate_walk_min
from .http import request


def search_places(query: str, lat: float | None = None, lng: float | None = None, radius_m: int = 3000) -> dict:
    if not settings.kakao_key:
        if not settings.demo_mode:
            return fail(KEY_MISSING, "KAKAO_REST_API_KEY가 설정되지 않았어요. backend/.env를 확인해 주세요.")
        q = query.replace(" ", "")
        hits = [{"name": n, "address": v["address"], "road_address": v["address"], "lat": v["lat"], "lng": v["lng"],
                 "url": None} for n, v in seed.PLACES.items()
                if n.replace(" ", "") in q or q in n.replace(" ", "") or q in v["address"].replace(" ", "")]
        if not hits:
            return fail(NO_RESULT, f"'{query}' 검색 결과가 없어요.")
        return ok({"places": hits}, demo=True)
    params: dict = {"query": query, "size": 5}
    if lat is not None and lng is not None:
        params.update({"y": lat, "x": lng, "radius": radius_m})
    r, err = request("GET", "https://dapi.kakao.com/v2/local/search/keyword.json", params=params,
                     headers={"Authorization": f"KakaoAK {settings.kakao_key}"})
    if err:
        return err
    docs = r.json().get("documents", [])
    if not docs:
        return fail(NO_RESULT, f"'{query}' 검색 결과가 없어요.")
    return ok({"places": [{"name": d["place_name"], "address": d.get("address_name"),
                           "road_address": d.get("road_address_name"), "lat": float(d["y"]), "lng": float(d["x"]),
                           "url": d.get("place_url")} for d in docs]})


def walk_route(from_lat: float, from_lng: float, to_lat: float, to_lng: float) -> dict:
    try:
        coords = [float(from_lat), float(from_lng), float(to_lat), float(to_lng)]
    except (TypeError, ValueError):
        return fail(INVALID_INPUT, "좌표는 숫자여야 해요.")
    if not settings.tmap_key:
        if not settings.demo_mode:
            return fail(KEY_MISSING, "TMAP_APP_KEY가 설정되지 않았어요. 이동 시간을 확인할 수 없어요.")
        mins, dist = estimate_walk_min(*coords)
        return ok({"minutes": mins, "distance_m": dist, "source": "estimate"}, demo=True,
                  note="직선거리로 계산한 예상 시간")
    body = {"startX": coords[1], "startY": coords[0], "endX": coords[3], "endY": coords[2],
            "reqCoordType": "WGS84GEO", "resCoordType": "WGS84GEO",
            "startName": "출발", "endName": "도착"}
    r, err = request("POST", "https://apis.openapi.sk.com/tmap/routes/pedestrian?version=1", json=body,
                     headers={"appKey": settings.tmap_key})
    if err:
        return err
    feats = r.json().get("features") or []
    props = (feats[0].get("properties") if feats else None) or {}
    if "totalTime" not in props:
        return fail(NO_RESULT, "보행 경로를 찾지 못했어요.")
    return ok({"minutes": max(1, round(props["totalTime"] / 60)), "distance_m": int(props.get("totalDistance", 0)),
               "source": "tmap"})


registry.register(ToolSpec(
    name="kakao_search_places",
    description="미션 장소나 공지에 적힌 주소가 실제 어떤 장소인지 좌표와 함께 확인할 때 쓴다. "
                "장소 이름만으로는 어떤 행사가 열리는지 알 수 없으므로 행사와 연결하는 근거로 쓰지 않는다.",
    parameters={"type": "object", "properties": {
        "query": {"type": "string", "description": "장소명 또는 주소"},
        "lat": {"type": "number"}, "lng": {"type": "number"},
        "radius_m": {"type": "integer", "description": "검색 반경(m), 기본 3000"}}, "required": ["query"]},
    func=search_places, kind="external", source="카카오 로컬 키워드 검색 API", required=["query"]))

registry.register(ToolSpec(
    name="tmap_walk_route",
    description="두 장소 사이를 걸어서 몇 분 걸리는지 확인할 때 쓴다. 공연 입장 마감에서 거꾸로 계산하려면 "
                "마지막 미션 장소에서 공연장까지의 보행 시간이 필요하다. 좌표는 kakao_search_places/미션 좌표를 쓴다.",
    parameters={"type": "object", "properties": {
        "from_lat": {"type": "number"}, "from_lng": {"type": "number"},
        "to_lat": {"type": "number"}, "to_lng": {"type": "number"}},
        "required": ["from_lat", "from_lng", "to_lat", "to_lng"]},
    func=walk_route, kind="external", source="TMAP 보행자 경로 API",
    required=["from_lat", "from_lng", "to_lat", "to_lng"]))
