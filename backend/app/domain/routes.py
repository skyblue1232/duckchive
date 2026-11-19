"""코스 동선·길찾기·주변 장소·여행 코스 제안 (카카오 로컬 + TMAP).

외부 호출은 `call(tool, args, purpose)` 로만 한다:
  - API 화면(코스 경로 보기)은 registry 를 바로 부르는 `direct_call`
  - Agent 는 Worker 를 거치는 함수를 넘겨 실행 이벤트·재시도·캐시가 그대로 남게 한다
같은 장소 좌표와 같은 구간 경로는 DB(geo_cache·route_cache)에 저장해 외부 API 호출 수를 줄인다.
예상값(키 없음·API 실패 시 직선거리 계산)은 estimated=True 로 표시한다 — 지어낸 값을 사실처럼 말하지 않는다.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Callable

from ..config import settings
from ..db import tx
from ..tools import registry
from ..tools.geo import haversine_m
from ..tools.transit import CATEGORIES, estimate_transit

Call = Callable[[str, dict, str], dict]
NON_PLACES = {"", "어디서나", "어디든", "어디서든", "집", "온라인", "전국 어디든", "서울 어디든"}
WALK_ONLY_M = 1200         # 이 거리 이하는 걷기
SAME_PLACE_M = 30
ROUTE_TTL = timedelta(days=7)
DWELL = {"tour": 60, "cafe": 40, "food": 50, "culture": 60}
KIND = {"tour": "visit", "cafe": "visit", "food": "eat", "culture": "visit"}


def direct_call(tool: str, args: dict, purpose: str = "") -> dict:
    return registry.call(tool, args)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _norm(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def _live(tool_key: str) -> bool:
    """실제 API 키가 있으면 예상값 캐시는 버리고 다시 조회한다."""
    return bool(settings.tmap_key if tool_key == "tmap" else settings.kakao_key)


# ---- 장소 → 좌표 ---------------------------------------------------------------

def geocode(name: str, address: str | None = None, call: Call = direct_call) -> dict | None:
    """장소 이름(+주소 힌트)을 좌표로. 결과는 geo_cache 에 저장한다."""
    name = _norm(name)
    if name in NON_PLACES:
        return None
    key = f"{name}|{_norm(address)}"
    with tx() as c:
        row = c.execute("SELECT * FROM geo_cache WHERE query=?", (key,)).fetchone()
    if row and not (row["source"] == "estimate" and _live("kakao")):
        return {"name": row["name"], "address": row["address"], "lat": row["lat"], "lng": row["lng"], "cached": True}
    r = call("kakao_search_places", {"query": name}, f"'{name}' 위치 찾기")
    if not r.get("ok"):
        return None
    places = r["data"]["places"]
    # 주소 힌트(예: '서울 마포구')와 지역이 겹치는 결과를 먼저 고른다
    hint = [t for t in _norm(address).split(" ")[:2] if t]
    pick = next((p for p in places if hint and all(h[:2] in (p.get("address") or "") for h in hint)), places[0])
    src = "estimate" if (r.get("meta") or {}).get("demo") else "kakao"
    with tx() as c:
        c.execute("INSERT OR REPLACE INTO geo_cache VALUES(?,?,?,?,?,?,?)",
                  (key, pick["name"], pick.get("address"), pick["lat"], pick["lng"], src, _now()))
    return {"name": pick["name"], "address": pick.get("address"), "lat": pick["lat"], "lng": pick["lng"], "url": pick.get("url")}


def mission_point(m: dict, call: Call = direct_call) -> dict | None:
    if m.get("lat") is not None and m.get("lng") is not None:
        return {"id": m["id"], "name": m.get("place_name") or m["title"], "title": m["title"], "lat": m["lat"], "lng": m["lng"]}
    g = geocode(m.get("place_name") or "", m.get("address"), call)
    return {"id": m["id"], "name": g["name"], "title": m["title"], "lat": g["lat"], "lng": g["lng"]} if g else None


# ---- 구간 경로 -------------------------------------------------------------------

def _cache_get(key: str, live_tool: str) -> dict | None:
    with tx() as c:
        row = c.execute("SELECT * FROM route_cache WHERE key=?", (key,)).fetchone()
    if not row:
        return None
    if row["source"] == "estimate" and _live(live_tool):
        return None
    if datetime.fromisoformat(row["created_at"]) < datetime.now(timezone.utc) - ROUTE_TTL:
        return None
    return {**json.loads(row["data"]), "cached": True}


def _cache_put(key: str, data: dict) -> None:
    with tx() as c:
        c.execute("INSERT OR REPLACE INTO route_cache VALUES(?,?,?,?)",
                  (key, json.dumps(data, ensure_ascii=False), "estimate" if data.get("estimated") else "api", _now()))


def _walk(a: dict, b: dict, call: Call) -> dict:
    r = call("tmap_walk_route", {"from_lat": a["lat"], "from_lng": a["lng"], "to_lat": b["lat"], "to_lng": b["lng"]},
             f"{a['name']} → {b['name']} 도보")
    if r.get("ok"):
        d = r["data"]
        return {"mode": "walk", "minutes": d["minutes"], "distance_m": d["distance_m"], "fare": 0, "transfers": 0,
                "steps": [{"mode": "WALK", "label": "도보", "minutes": d["minutes"], "from": a["name"], "to": b["name"]}],
                "estimated": d.get("source") != "tmap"}
    return {"mode": "walk", "minutes": None, "error": r["error"]["message"], "estimated": True, "steps": []}


def leg(a: dict, b: dict, mode: str = "auto", call: Call = direct_call) -> dict:
    """두 지점 사이 이동. mode: auto(가까우면 도보, 멀면 대중교통) | walk | transit"""
    dist = haversine_m(a["lat"], a["lng"], b["lat"], b["lng"])
    base = {"from": a["name"], "to": b["name"], "from_id": a.get("id"), "to_id": b.get("id")}
    if dist < SAME_PLACE_M:
        return {**base, "mode": "same", "minutes": 0, "distance_m": int(dist), "fare": 0, "transfers": 0, "steps": [],
                "estimated": False}
    want = "walk" if mode == "walk" or (mode == "auto" and dist <= WALK_ONLY_M) else "transit"
    key = f"{want}:{a['lat']:.4f},{a['lng']:.4f}>{b['lat']:.4f},{b['lng']:.4f}"
    hit = _cache_get(key, "tmap")
    if hit:
        return {**base, **hit}
    if want == "walk":
        out = _walk(a, b, call)
    else:
        r = call("tmap_transit_route", {"from_lat": a["lat"], "from_lng": a["lng"], "to_lat": b["lat"], "to_lng": b["lng"]},
                 f"{a['name']} → {b['name']} 대중교통")
        reason = (r.get("meta") or {}).get("reason")
        if r.get("ok"):
            d = r["data"]
            out = {"mode": "transit", "minutes": d["minutes"], "distance_m": d.get("distance_m"), "fare": d.get("fare"),
                   "transfers": d.get("transfers", 0), "walk_min": d.get("walk_min"), "steps": d["legs"],
                   "estimated": d.get("source") != "tmap"}
        elif reason == "too_close":
            out = _walk(a, b, call)
        elif reason == "long_distance":
            out = {"mode": "long", "minutes": None, "distance_m": int(dist), "steps": [], "estimated": False,
                   "note": "도시 사이 이동이라 기차·고속버스 예매 정보를 확인해 주세요."}
        else:   # 키 오류·장애 → 지어내지 않고 '예상'으로만
            e = estimate_transit(a["lat"], a["lng"], b["lat"], b["lng"])
            out = {"mode": "transit", "minutes": e["minutes"], "distance_m": e["distance_m"], "fare": e["fare"],
                   "transfers": e["transfers"], "steps": e["legs"], "estimated": True,
                   "note": "대중교통 정보를 불러오지 못해 거리로 계산한 예상 시간이에요."}
    if out.get("minutes") is not None:
        _cache_put(key, out)
    return {**base, **out}


def summarize(legs: list[dict]) -> dict:
    known = [lg for lg in legs if lg.get("minutes") is not None]
    return {"total_min": sum(lg["minutes"] for lg in known), "total_fare": sum(lg.get("fare") or 0 for lg in known),
            "walk_legs": sum(1 for lg in known if lg["mode"] == "walk"),
            "transit_legs": sum(1 for lg in known if lg["mode"] == "transit"),
            "unknown_legs": len(legs) - len(known), "estimated": any(lg.get("estimated") for lg in legs)}


# ---- 코스 동선 --------------------------------------------------------------------

def course_route(course: dict, mode: str = "auto", origin: dict | None = None, call: Call = direct_call) -> dict:
    """코스 미션 순서대로 이동 경로. origin(출발지)이 있으면 출발지 → 첫 장소 구간을 앞에 붙인다."""
    points, unresolved = [], []
    for m in sorted(course["missions"], key=lambda x: x["order"]):
        p = mission_point(m, call)
        if p:
            points.append(p)
        elif _norm(m.get("place_name")) not in NON_PLACES:
            unresolved.append(m["title"])
    if origin:
        points.insert(0, {"id": "origin", "name": origin["name"], "title": "출발", "lat": origin["lat"], "lng": origin["lng"]})
    legs = [leg(points[i], points[i + 1], mode, call) for i in range(len(points) - 1)]
    return {"mode": mode, "points": points, "legs": legs, "unresolved": unresolved, **summarize(legs)}


def place_to_place(origin: str, dest: str, mode: str = "auto", call: Call = direct_call) -> dict:
    a, b = geocode(origin, None, call), geocode(dest, None, call)
    missing = [n for n, g in ((origin, a), (dest, b)) if not g]
    if missing:
        return {"error": "not_found", "missing": missing}
    lg = leg({**a, "id": "from"}, {**b, "id": "to"}, mode, call)
    return {"origin": a, "dest": b, "legs": [lg], **summarize([lg])}


# ---- 주변 장소 · 여행 코스 제안 --------------------------------------------------------

def nearby(anchor: dict, category: str = "cafe", radius_m: int = 800, call: Call = direct_call) -> dict:
    r = call("kakao_category_search", {"lat": anchor["lat"], "lng": anchor["lng"], "category": category, "radius_m": radius_m},
             f"{anchor['name']} 근처 {CATEGORIES[category][1]}")
    if not r.get("ok"):
        return {"anchor": anchor, "category": CATEGORIES[category][1], "places": [], "error": r["error"]["message"]}
    return {"anchor": anchor, "category": r["data"]["category"], "places": r["data"]["places"],
            "estimated": bool((r.get("meta") or {}).get("demo"))}


def _order_greedy(start: dict, stops: list[dict]) -> list[dict]:
    """가장 가까운 곳부터 차례로 (이동이 짧은 순서)."""
    out, cur, rest = [], start, list(stops)
    while rest:
        nxt = min(rest, key=lambda s: haversine_m(cur["lat"], cur["lng"], s["lat"], s["lng"]))
        out.append(nxt)
        rest.remove(nxt)
        cur = nxt
    return out


def suggest_trip(area: str, themes: list[str] | None = None, call: Call = direct_call) -> dict:
    """지역 이름으로 하루 코스 제안: 가볼 만한 곳 2 · 카페 1 · 맛집 1 을 골라 가까운 순서로 잇고 이동을 붙인다."""
    center = geocode(area, None, call)
    if not center:
        return {"error": "not_found", "area": area}
    plan = themes or ["tour", "cafe", "tour", "food"]
    picked, seen = [], set()
    # 동네 이름(성수)은 좁게, 도시 이름(부산)은 후보가 모자라면 반경을 넓혀 다시 찾는다
    for radius in (2500, 8000, 20000):
        for cat in dict.fromkeys(plan):
            n = plan.count(cat) - sum(1 for p in picked if p["kind"] == cat)
            if n <= 0:
                continue
            r = call("kakao_category_search", {"lat": center["lat"], "lng": center["lng"], "category": cat, "radius_m": radius},
                     f"{area} {CATEGORIES[cat][1]} 후보")
            if not r.get("ok"):
                continue
            for p in r["data"]["places"]:
                if p["name"] in seen or p["name"] == center["name"]:
                    continue
                seen.add(p["name"])
                picked.append({**p, "kind": cat})
                n -= 1
                if n <= 0:
                    break
        if len(picked) >= min(3, len(plan)):
            break
    if not picked:
        return {"error": "no_places", "area": area, "center": center}
    food = [p for p in picked if p["kind"] == "food"]
    ordered = _order_greedy(center, [p for p in picked if p["kind"] != "food"])
    if food:   # 맛집은 마지막 장소 근처로 끝에
        ordered += _order_greedy(ordered[-1] if ordered else center, food)
    stops = [{"id": f"s{i + 1}", "name": p["name"], "title": f"{p['name']} · {CATEGORIES[p['kind']][1]}", "address": p.get("address"),
              "lat": p["lat"], "lng": p["lng"], "category": CATEGORIES[p["kind"]][1], "kind": KIND[p["kind"]],
              "dwell_min": DWELL[p["kind"]], "url": p.get("url")} for i, p in enumerate(ordered)]
    legs = [leg(stops[i], stops[i + 1], "auto", call) for i in range(len(stops) - 1)]
    stay = sum(s["dwell_min"] for s in stops)
    sm = summarize(legs)
    return {"area": area, "center": center, "stops": stops, "legs": legs, "stay_min": stay,
            "day_min": stay + sm["total_min"], **sm}
