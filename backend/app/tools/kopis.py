"""KOPIS 공연예술통합전산망 Open API Tool (F3002 후보 조회 / F3003 상세 조회).

- 공연 목록: GET /openApi/restful/pblprfr  (XML)
- 공연 상세: GET /openApi/restful/pblprfr/{mt20id}
- 공연시설 상세: GET /openApi/restful/prfplc/{mt10id}  (좌표 la, lo)
이용 조건: 서비스키 발급 필요, 일일 호출 한도는 발급 안내를 따른다 (docs/api-sources.md).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta

from ..config import settings
from ..data import seed
from .base import NO_RESULT, NOT_FOUND, INVALID_INPUT, KEY_MISSING, ToolSpec, fail, ok, registry
from .http import request

BASE = "http://www.kopis.or.kr/openApi/restful"
WEEKDAYS = "월화수목금토일"


def _parse_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_dtguidance(text: str) -> list[dict]:
    """'금요일(19:00), 토요일(17:00, 20:00)' → [{weekday:'금', time:'19:00'}...]. 범위('월요일 ~ 금요일')도 펼친다."""
    out: list[dict] = []
    pat = re.compile(r"([월화수목금토일])요일(?:\s*~\s*([월화수목금토일])요일)?\s*\(([^)]*)\)")
    for m in pat.finditer(text or ""):
        a, b, times = m.group(1), m.group(2), m.group(3)
        i = WEEKDAYS.index(a)
        j = WEEKDAYS.index(b) if b else i
        days = [WEEKDAYS[k % 7] for k in range(i, j + 1 if j >= i else j + 8)]
        for d in days:
            for t in re.findall(r"\d{1,2}:\d{2}", times):
                out.append({"weekday": d, "time": t.zfill(5)})
    return out


def _xml_items(text: str) -> list[dict]:
    root = ET.fromstring(text)
    return [{c.tag: (c.text or "").strip() for c in db} for db in root.iter("db")]


def search_performances(date: str | None = None, keyword: str | None = None, area: str | None = None) -> dict:
    requested = date
    d = _parse_date(date) if date else None
    if date and d is None:
        return fail(INVALID_INPUT, "date는 YYYY-MM-DD 형식이어야 해요.")
    queried = d or datetime.now().date()          # 기본값: 오늘
    basis = {"requested": requested, "queried": queried.isoformat(),
             "defaulted": requested is None}
    if not settings.kopis_key:
        if not settings.demo_mode:
            return fail(KEY_MISSING, "KOPIS_API_KEY가 설정되지 않았어요. backend/.env를 확인해 주세요.")
        items = [p for p in seed.PERFORMANCES if not keyword or keyword.replace(" ", "")[:3] in p["name"].replace(" ", "")
                 or any(tok in p["name"] for tok in keyword.split())]
        if not items:
            return fail(NO_RESULT, "조건에 맞는 공연을 찾지 못했어요.", basis=basis)
        return ok({"performances": [_brief(p) for p in items]}, basis=basis, demo=True)
    params = {"service": settings.kopis_key, "stdate": queried.strftime("%Y%m%d"),
              "eddate": (queried + timedelta(days=30)).strftime("%Y%m%d"), "cpage": 1, "rows": 10}
    if keyword:
        params["shprfnm"] = keyword
    if area:
        params["signgucode"] = area
    r, err = request("GET", f"{BASE}/pblprfr", params=params)
    if err:
        return err
    try:
        items = _xml_items(r.text)
    except ET.ParseError:
        return fail("UPSTREAM_ERROR", "KOPIS 응답을 해석하지 못했어요.")
    if not items:
        return fail(NO_RESULT, "조건에 맞는 공연을 찾지 못했어요.", basis=basis)
    perfs = [{"id": i.get("mt20id"), "name": i.get("prfnm"), "venue": i.get("fcltynm"),
              "start": i.get("prfpdfrom"), "end": i.get("prfpdto"), "state": i.get("prfstate")} for i in items]
    return ok({"performances": perfs}, basis=basis)


def _brief(p: dict) -> dict:
    return {k: p[k] for k in ("id", "name", "venue", "start", "end", "state")}


def get_performance_detail(performance_id: str, date: str | None = None) -> dict:
    d = _parse_date(date) if date else None
    if date and d is None:
        return fail(INVALID_INPUT, "date는 YYYY-MM-DD 형식이어야 해요.")
    if not settings.kopis_key:
        if not settings.demo_mode:
            return fail(KEY_MISSING, "KOPIS_API_KEY가 설정되지 않았어요. backend/.env를 확인해 주세요.")
        p = next((x for x in seed.PERFORMANCES if x["id"] == performance_id), None)
        if not p:
            return fail(NOT_FOUND, "해당 공연을 찾을 수 없어요.")
        venue = seed.VENUE if p["venue_id"] == seed.VENUE["id"] else {
            "id": p["venue_id"], "name": p["venue"], "address": None, "lat": None, "lng": None}
        return ok(_detail(p["id"], p["name"], p["start"], p["end"], p["runtime"], p["dtguidance"], venue, d), demo=True)
    r, err = request("GET", f"{BASE}/pblprfr/{performance_id}", params={"service": settings.kopis_key})
    if err:
        return err
    try:
        items = _xml_items(r.text)
    except ET.ParseError:
        return fail("UPSTREAM_ERROR", "KOPIS 응답을 해석하지 못했어요.")
    if not items:
        return fail(NOT_FOUND, "해당 공연을 찾을 수 없어요.")
    it = items[0]
    venue = {"id": it.get("mt10id"), "name": it.get("fcltynm"), "address": None, "lat": None, "lng": None}
    if it.get("mt10id"):
        r2, err2 = request("GET", f"{BASE}/prfplc/{it['mt10id']}", params={"service": settings.kopis_key})
        if not err2:
            try:
                v = _xml_items(r2.text)
                if v:
                    venue["address"] = v[0].get("adres")
                    venue["lat"] = float(v[0]["la"]) if v[0].get("la") else None
                    venue["lng"] = float(v[0]["lo"]) if v[0].get("lo") else None
            except (ET.ParseError, ValueError):
                pass
    return ok(_detail(it.get("mt20id"), it.get("prfnm"), it.get("prfpdfrom"), it.get("prfpdto"),
                      it.get("prfruntime"), it.get("dtguidance"), venue, d))


def _detail(pid, name, start, end, runtime, dtg, venue, d: date | None) -> dict:
    sessions = parse_dtguidance(dtg or "")
    data = {"id": pid, "name": name, "period": {"start": start, "end": end}, "runtime": runtime,
            "venue": venue, "sessions": sessions, "sessions_raw": dtg}
    if d:
        wd = WEEKDAYS[d.weekday()]
        data["sessions_on_date"] = {"date": d.isoformat(), "times": [s["time"] for s in sessions if s["weekday"] == wd]}
    return data


registry.register(ToolSpec(
    name="kopis_search_performances",
    description="사용자가 가려는 공연(콘서트·팬미팅 등)의 후보를 찾을 때 쓴다. 공연명 키워드와 기준 날짜로 목록을 조회한다. "
                "날짜를 안 주면 오늘 기준이며, 기준이 다르면 응답의 meta.basis에 밝힌다.",
    parameters={"type": "object", "properties": {
        "date": {"type": "string", "description": "기준 날짜 YYYY-MM-DD (생략 시 오늘)"},
        "keyword": {"type": "string", "description": "공연명 키워드 (아티스트명)"},
        "area": {"type": "string", "description": "KOPIS 지역코드(선택)"}}},
    func=search_performances, kind="external", source="KOPIS 공연목록 API"))

registry.register(ToolSpec(
    name="kopis_get_performance_detail",
    description="공연 후보가 정해진 뒤, 회차(요일·시각)와 공연장 위치를 확인할 때 쓴다. "
                "performance_id는 kopis_search_performances 결과의 id를 그대로 넣는다. date를 주면 그날 회차만 추려 준다.",
    parameters={"type": "object", "properties": {
        "performance_id": {"type": "string", "description": "공연 ID (mt20id)"},
        "date": {"type": "string", "description": "방문일 YYYY-MM-DD"}}, "required": ["performance_id"]},
    func=get_performance_detail, kind="external", source="KOPIS 공연상세·공연시설상세 API",
    required=["performance_id"]))
