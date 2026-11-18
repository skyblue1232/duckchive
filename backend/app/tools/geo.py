"""지오 계산 (모델이 아니라 코드가 한다)."""
from __future__ import annotations

import math


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def estimate_walk_min(lat1, lng1, lat2, lng2) -> tuple[int, int]:
    """직선거리 ×1.3(우회 보정) ÷ 분당 80m. '추정'이므로 호출 측이 estimate로 표시해야 한다."""
    dist = haversine_m(lat1, lng1, lat2, lng2) * 1.3
    return max(1, math.ceil(dist / 80)), int(dist)
