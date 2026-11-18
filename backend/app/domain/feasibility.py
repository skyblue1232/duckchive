"""제약 적합성 계산 (F3008). 이동·체류·마감 비교는 모델이 아니라 이 코드가 한다.

핵심 식:
  마지막 미션 출발 한계 = 입장 마감 − 마지막 미션→공연장 도보 − 사용자 여유
  예) 17:30 − 18분 − 10분 = 17:02
확인하지 못한 값(대기 시간, 실제 운영 여부)은 지어내지 않고 '조건부 가능'으로 안내한다.
"""
from __future__ import annotations

from .plans import hm_to_min, min_to_hm


def apply_busy(start: int, deadline: int, busy: list[tuple[int, int, str]]) -> tuple[int, int, list[dict]]:
    """동의한 일정의 점유 시간을 반영한다. 시작 시각이 일정 안이면 일정 종료로 미루고, 구간 중간이면 마감을 당긴다."""
    notes = []
    for s, e, title in sorted(busy):
        if s <= start < e:
            notes.append({"kind": "start_shifted", "title": title, "from": min_to_hm(start), "to": min_to_hm(e)})
            start = e
        elif start < s < deadline:
            notes.append({"kind": "deadline_cut", "title": title, "from": min_to_hm(deadline), "to": min_to_hm(s)})
            deadline = s
    return start, deadline, notes


def build_timeline(missions: list[dict], start: int, legs: list[int | None], final_leg: int | None,
                   entry: int, margin: int, extra_dwell: dict[str, int] | None = None) -> dict:
    """순서대로 미션을 돌 때의 시각표. legs[i]는 i번째→i+1번째 보행(분), None이면 확인 불가."""
    extra_dwell = extra_dwell or {}
    t = start
    rows, unknown = [], []
    for i, m in enumerate(missions):
        walk = 0
        if i > 0:
            walk = legs[i - 1] if i - 1 < len(legs) else None
            if walk is None:
                unknown.append(f"{missions[i-1]['title']} → {m['title']}")
                walk = 0
        arrive = t + walk
        dwell = m["dwell_min"] + extra_dwell.get(m["id"], 0)
        leave = arrive + dwell
        rows.append({"mission_id": m["id"], "title": m["title"], "walk_before": walk, "arrive": min_to_hm(arrive),
                     "leave": min_to_hm(leave), "dwell": dwell})
        t = leave
    if final_leg is None:
        unknown.append("마지막 장소 → 공연장")
    fl = final_leg or 0
    last_departure_limit = entry - fl - margin
    arrive_venue = t + fl
    feasible = (not unknown) and bool(rows) and t <= last_departure_limit
    return {"timeline": rows, "last_finish": min_to_hm(t), "final_leg": final_leg,
            "last_departure_limit": min_to_hm(last_departure_limit), "arrive_venue": min_to_hm(arrive_venue),
            "slack_min": last_departure_limit - t, "feasible": feasible, "undetermined": unknown,
            "formula": f"입장 {min_to_hm(entry)} − 도보 {fl}분 − 여유 {margin}분 = {min_to_hm(last_departure_limit)}"}


def next_drop(missions: list[dict], pinned: set[str], legs_cost: dict[str, int]) -> dict | None:
    """줄일 미션 하나를 고른다: 고정·필수가 아닌 것 중 (체류+이동) 비용이 가장 큰 미션. 같으면 뒤에 있는 것."""
    cands = [m for m in missions if m["id"] not in pinned and m.get("optional", True)]
    if not cands:
        return None
    return max(cands, key=lambda m: (m["dwell_min"] + legs_cost.get(m["id"], 0), m["order"]))


def to_min(t: str | None) -> int | None:
    return hm_to_min(t)
