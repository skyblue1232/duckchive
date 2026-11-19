"""길찾기 · 주변 장소 · 여행 코스 응답 (카카오 로컬 + TMAP 결과를 사용자 말로).

응답 dict 에는 화면 블록용 데이터(route / nearby / trip / trip_draft)를 함께 싣는다.
예상값(직선거리 계산)이 섞였으면 문장 끝에 그렇다고 알린다 — 지어낸 값을 사실처럼 말하지 않는다.
"""
from __future__ import annotations

import re


def ida(word: str) -> str:
    """받침 있으면 '이에요', 없으면 '예요' (카페예요 / 맛집이에요)."""
    ch = word.strip()[-1:] if word.strip() else ""
    has_final = "가" <= ch <= "힣" and (ord(ch) - 0xAC00) % 28 != 0
    return "이에요" if has_final else "예요"


def _won(n) -> str:
    return f"{int(n):,}원" if n else ""


def leg_text(lg: dict) -> str:
    if lg["mode"] == "same":
        return "같은 장소"
    if lg["mode"] == "long":
        return lg.get("note", "장거리 이동")
    if lg.get("minutes") is None:
        return "이동 시간을 확인하지 못했어요"
    if lg["mode"] == "walk":
        return f"도보 {lg['minutes']}분" + (f" ({lg['distance_m']:,}m)" if lg.get("distance_m") else "")
    ride = [st["label"] for st in lg.get("steps", []) if st.get("mode") not in ("WALK", "TRANSIT")]
    how = " → ".join(dict.fromkeys(ride)) if ride else "대중교통"
    extra = ", ".join(x for x in [f"환승 {lg['transfers']}번" if lg.get("transfers") else "", _won(lg.get("fare"))] if x)
    return f"{how} {lg['minutes']}분" + (f" ({extra})" if extra else "")


def _est_note(r: dict) -> str:
    return " 일부 이동 시간은 직선거리로 계산한 예상 시간이라 실제와 다를 수 있어요." if r.get("estimated") else ""


def _basis(r: dict) -> list:
    return [{"label": "이동 시간", "value": f"총 {r.get('total_min', 0)}분", "source": "tmap_transit_route",
             "estimated": bool(r.get("estimated"))},
            {"label": "장소 위치", "value": "카카오 장소 검색", "source": "kakao_search_places"}]


def route(run, s, base) -> dict:
    r = s["facts"]["travel"]
    if r.get("error") == "not_found":
        return {**base, "judgement": "hold",
                "reply": f"'{', '.join(r['missing'])}'을(를) 찾지 못했어요. 장소 이름을 조금 더 정확히 알려 주세요. (예: 홍대입구역, 롤링홀)"}
    if r["kind"] == "p2p":
        lg = r["legs"][0]
        o, d = r["origin"]["name"], r["dest"]["name"]
        if lg["mode"] == "walk" and lg.get("minutes") is not None:
            txt = f"{o}에서 {d}까지 걸어서 {lg['minutes']}분 걸려요."
        elif lg["mode"] == "transit" and lg.get("minutes") is not None:
            extra = ", ".join(x for x in [f"환승 {lg['transfers']}번" if lg.get("transfers") else "", _won(lg.get("fare"))] if x)
            txt = f"{o}에서 {d}까지 대중교통으로 {lg['minutes']}분 걸려요" + (f" ({extra})." if extra else ".")
        else:
            txt = f"{o}에서 {d}까지: {leg_text(lg)}."
        if lg["mode"] == "transit":
            path = [st["label"] + (f"({st['from']}→{st['to']})" if st.get("from") else "")
                    for st in lg.get("steps", []) if st.get("mode") not in ("WALK", "TRANSIT")]
            if path:
                txt += " 경로: " + " → ".join(path) + "."
        return {**base, "reply": txt + _est_note(r), "judgement": "ok", "route": r, "basis": _basis(r)}
    if not r["legs"]:
        return {**base, "judgement": "hold", "route": r,
                "reply": "이 코스에는 위치를 확인할 수 있는 장소가 두 곳 이상 없어서 이동 경로를 계산하지 못했어요."}
    parts = [f"도보 {r['walk_legs']}구간" if r["walk_legs"] else "",
             f"대중교통 {r['transit_legs']}구간" if r["transit_legs"] else "",
             f"교통비 약 {_won(r['total_fare'])}" if r["total_fare"] else ""]
    parts = [p for p in parts if p]
    head = f"'{r['course_title']}' 코스 이동은 총 {r['total_min']}분이에요" + (f" ({', '.join(parts)})." if parts else ".")
    tail = ""
    if r.get("unresolved"):
        tail += f" 위치를 찾지 못한 곳: {', '.join(r['unresolved'])}."
    if r.get("origin_missing"):
        tail += " 말씀하신 출발지는 찾지 못해서 코스 첫 장소부터 계산했어요."
    return {**base, "reply": head + tail + _est_note(r), "judgement": "ok", "route": r,
            "basis": _basis(r)}


def nearby(run, s, base) -> dict:
    r = s["facts"]["travel"]
    if r.get("error") == "not_found":
        return {**base, "judgement": "hold",
                "reply": f"'{', '.join(r['missing'])}'의 위치를 찾지 못했어요. 장소 이름을 조금 더 정확히 알려 주세요."}
    if not r.get("places"):
        return {**base, "judgement": "hold", "nearby": r,
                "reply": f"{r['anchor_label']} 근처 800m 안에서 {r['category']}을(를) 찾지 못했어요."}
    top = r["places"][:5]
    # 상세 목록은 화면 카드(nearby)에 있으니 말은 짧게
    return {**base, "reply": f"{r['anchor_label']} 근처 {r['category']} {len(top)}곳을 가까운 순으로 찾았어요. "
                             f"가장 가까운 곳은 {top[0]['name']}, {top[0]['distance_m']}m 거리예요.",
            "judgement": "ok", "nearby": r,
            "basis": [{"label": "기준 장소", "value": r["anchor"]["name"], "source": "kakao_search_places"},
                      {"label": "검색 반경", "value": "800m", "source": "kakao_category_search"}]}


def trip(run, s, base) -> dict:
    r = s["facts"]["travel"]
    if r.get("error"):
        return {**base, "judgement": "hold",
                "reply": f"'{r['area']}' 주변에서 코스로 묶을 장소를 찾지 못했어요. 다른 동네 이름으로 물어봐 주세요."}
    stops = r["stops"]
    hours = round(r["day_min"] / 60, 1)
    draft = {"title": f"{r['area']} 하루 코스", "category": "course", "subcategory": "oneday", "artist": "",
             "summary": f"토마가 제안한 {r['area']} 코스 · {len(stops)}곳 · 약 {hours}시간",
             "missions": [{"title": st["title"], "place_name": st["name"], "address": st.get("address"), "lat": st["lat"],
                           "lng": st["lng"], "kind": st["kind"], "dwell_min": st["dwell_min"]} for st in stops]}
    names = " → ".join(st["name"] for st in stops)
    # 영상·방송 속 코스를 따라가고 싶다는 말: 그 장소들은 확인할 수 없으니 지어내지 않고 솔직하게 말한다
    seen = re.search(r"유튜브|영상|방송|브이로그|예능|에\s*나온|나왔던|따라", run.message)
    lead = (f"영상에 나온 장소는 제가 직접 확인할 수 없어서, 그대로 안내하진 못해요. 대신 {r['area']}에서 실제로 갈 수 있는 곳으로 짜 봤어요. "
            "영상 속 가게 이름을 알려 주시면 그 순서대로 이동 경로를 계산해 드릴게요.\n") if seen else ""
    txt = lead + (f"{r['area']} 하루 코스를 짜 봤어요: {names}. 머무는 시간 포함 약 {hours}시간이에요 (이동 {r['total_min']}분). "
           "마음에 들면 '도감에 코스로 저장'을 눌러 내 코스로 담아 두세요." + _est_note(r))
    return {**base, "reply": txt, "judgement": "ok", "trip": r, "trip_draft": draft, "basis": _basis(r)}
