"""덕질 카테고리 체계 (대분류 4 → 소분류).

  투어   : 장소를 도는 것 — 생카 투어 · 성지순례 · 촬영지 · 팝업·전시
  챌린지 : 목표를 정해 해내는 것 — 기간은 당일만이 아니라 한 주 · 한 달 · 장기(몇 달·몇 년)
  코스   : 하루~며칠 동선을 짠 것 — 공연 날 동선 · 하루 코스 · 덕질 여행 (안에 투어 장소가 들어갈 수 있음)
  덕꾸   : 최애를 따라·꾸미는 것 — 최애 조합(만들어 먹기) · 손민수 · 굿즈 꾸미기

코스 문서에는 category(대분류)·subcategory(소분류)와 각 라벨을 같이 저장한다.
예전 6분류 값(saengka, sungji, daily, sonminsu, combo, trip)은 `normalize()` 가 새 체계로 바꾼다.
프론트 `@duckchive/config` 의 CATEGORIES 와 id 를 맞춘다.
"""
from __future__ import annotations

TAXONOMY: dict[str, dict] = {
    "tour": {"label": "투어", "subs": {"saengka": "생카 투어", "sungji": "성지순례", "filming": "촬영지", "popup": "팝업·전시"}},
    "challenge": {"label": "챌린지", "subs": {"day": "당일", "week": "한 주", "month": "한 달", "long": "장기"}},
    "course": {"label": "코스", "subs": {"concert": "공연 날 동선", "oneday": "하루 코스", "trip": "덕질 여행"}},
    "dukku": {"label": "덕꾸", "subs": {"combo": "최애 조합", "sonminsu": "손민수", "deco": "굿즈 꾸미기"}},
}
DEFAULT_SUB = {"tour": "saengka", "challenge": "day", "course": "oneday", "dukku": "combo"}

# 예전 6분류 → (대분류, 소분류)
LEGACY = {"saengka": ("tour", "saengka"), "sungji": ("tour", "sungji"), "daily": ("challenge", "day"),
          "sonminsu": ("dukku", "sonminsu"), "combo": ("dukku", "combo"), "trip": ("course", "trip")}


def resolve(category: str, subcategory: str | None = None) -> tuple[str, str]:
    """입력(새 체계 또는 예전 값)을 (대분류, 소분류)로. 모르는 값은 ValueError."""
    if category in LEGACY and category not in TAXONOMY:
        cat, sub = LEGACY[category]
        return cat, subcategory if subcategory in TAXONOMY[cat]["subs"] else sub
    if category not in TAXONOMY:
        raise ValueError(f"unknown category: {category}")
    subs = TAXONOMY[category]["subs"]
    return category, subcategory if subcategory in subs else DEFAULT_SUB[category]


def labels(category: str, subcategory: str) -> dict:
    t = TAXONOMY[category]
    return {"category": category, "category_label": t["label"],
            "subcategory": subcategory, "subcategory_label": t["subs"][subcategory]}


def normalize(course: dict) -> dict:
    """코스 문서의 분류 필드를 새 체계로 맞춘다(이미 맞으면 그대로)."""
    cat, sub = resolve(course.get("category") or "course", course.get("subcategory"))
    return {**course, **labels(cat, sub)}


def tree() -> list[dict]:
    return [{"id": k, "label": v["label"], "subs": [{"id": s, "label": l} for s, l in v["subs"].items()]}
            for k, v in TAXONOMY.items()]
