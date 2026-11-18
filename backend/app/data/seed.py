"""예시(시드) 데이터. 모든 장소·행사·공지는 시연용 가상 데이터이며 화면에 '예시'로 표시된다.

'리센느' 등 아티스트명은 기획서의 예시 표기를 따랐을 뿐, 실제 행사·장소와 무관하다.
"""
from __future__ import annotations

VENUE = {
    "id": "FC-DEMO-01", "name": "올림픽공원 KSPO돔 (예시)",
    "address": "서울 송파구 올림픽로 424", "lat": 37.5205, "lng": 127.1270,
}

PERFORMANCES = [
    {
        "id": "PF-DEMO-001", "name": "리센느 팬콘서트 [예시]", "venue": VENUE["name"],
        "venue_id": VENUE["id"], "start": "2026.11.20", "end": "2026.11.29",
        "state": "공연예정", "runtime": "2시간",
        # KOPIS dtguidance 형식 그대로
        "dtguidance": "금요일(19:00), 토요일(17:00), 일요일(16:00)",
    },
    {
        "id": "PF-DEMO-002", "name": "한로로 단독 콘서트 [예시]", "venue": "예시 홀",
        "venue_id": "FC-DEMO-02", "start": "2026.12.05", "end": "2026.12.06",
        "state": "공연예정", "runtime": "1시간 40분", "dtguidance": "토요일(18:00), 일요일(17:00)",
    },
]

PLACES = {  # kakao 로컬 검색 예시 응답의 기반 (이름 -> 장소)
    "카페 모모": {"address": "서울 송파구 방이동 1-1", "lat": 37.5100, "lng": 127.1100},
    "카페 라라": {"address": "서울 송파구 방이동 2-2", "lat": 37.5140, "lng": 127.1150},
    "책방 하나": {"address": "서울 송파구 방이동 3-3", "lat": 37.5170, "lng": 127.1190},
    "카페 두두": {"address": "서울 송파구 방이동 4-4", "lat": 37.5195, "lng": 127.1235},
    "올림픽공원 KSPO돔": {"address": VENUE["address"], "lat": VENUE["lat"], "lng": VENUE["lng"]},
}


def _rel(text, checked="2026-11-10", source="주최 측 공지 (예시)"):
    return {"text": text, "source": source, "checked_at": checked}


def _m(id_, order, title, place, addr, lat, lng, kind, dwell, optional, bound, rel, alt=None):
    m = {"id": id_, "order": order, "title": title, "place_name": place, "address": addr,
         "lat": lat, "lng": lng, "kind": kind, "dwell_min": dwell, "optional": optional,
         "event_bound": bound, "relation": rel}
    if alt:
        m["alt"] = alt
    return m


COURSES = [
    {
        "id": "course-saengka-3", "title": "공연 전 생카 4곳 · 리센느 생일 주간",
        "category": "course", "subcategory": "concert", "artist": "리센느",
        "creator": {"name": "토마덕", "badge": "성덕 Lv.3"},
        "summary": "공연 시작 전, 방이동 생일카페 3곳과 책방 방명록을 하루 동선으로.",
        "event_id": "EV-DEMO-01", "performance_id": "PF-DEMO-001",
        "event_period": {"start": "2026-11-14", "end": "2026-11-22"},
        "sample": True, "created_at": "2026-11-12T09:00:00+09:00",
        "missions": [
            _m("m1", 1, "카페 모모 · 컵홀더 받기", "카페 모모", "서울 송파구 방이동 1-1", 37.5100, 127.1100,
               "goods", 30, True, True, _rel("생일 이벤트 컵홀더 증정 장소")),
            _m("m2", 2, "카페 라라 · 포토존 한 장", "카페 라라", "서울 송파구 방이동 2-2", 37.5140, 127.1150,
               "photo", 25, True, True, _rel("메인 포토존 설치 (최애 생일 기념)")),
            _m("m3", 3, "책방 하나 · 방명록 한 줄", "책방 하나", "서울 송파구 방이동 3-3", 37.5170, 127.1190,
               "message", 20, True, False, _rel("팬 방명록 노트 상시 비치", source="장소 공식 안내 (예시)")),
            _m("m4", 4, "카페 두두 · 특전 인증", "카페 두두", "서울 송파구 방이동 4-4", 37.5195, 127.1235,
               "goods", 30, True, True, _rel("선착순 특전 증정"),
               alt={"title": "카페 두두 · 포토카드 교환 (대체)", "dwell_min": 15, "note": "특전 소진 시 공식 대체"}),
        ],
    },
    {
        "id": "course-sungji-1", "title": "뮤비 속 그 장소 · 한강 일몰 성지순례",
        "category": "tour", "subcategory": "sungji", "artist": "아이브",
        "creator": {"name": "성덕이", "badge": "성덕 Lv.5"},
        "summary": "뮤직비디오 촬영지 2곳을 순서대로 돈다.", "event_id": None, "performance_id": None,
        "event_period": None, "sample": True, "created_at": "2026-11-05T10:00:00+09:00",
        "missions": [
            _m("m1", 1, "뮤비 오프닝 계단", "예시 계단", "서울 용산구 (예시)", 37.5300, 126.9700,
               "photo", 20, False, False, _rel("오프닝 신 촬영지", "2026-11-01", "공식 메이킹 영상 (예시)")),
            _m("m2", 2, "한강 벤치 컷 따라 찍기", "예시 한강공원", "서울 용산구 (예시)", 37.5280, 126.9650,
               "photo", 20, True, False, _rel("후렴 신 촬영지", "2026-11-01", "공식 메이킹 영상 (예시)")),
        ],
    },
    {
        "id": "course-daily-1", "title": "오늘 안에 끝내는 응원 챌린지",
        "category": "challenge", "subcategory": "day", "duration_label": "오늘 하루", "artist": "BTS",
        "creator": {"name": "아미1호", "badge": "성덕 Lv.2"},
        "summary": "가볍게 시작하는 하루 미션 2개.", "event_id": None, "performance_id": None,
        "event_period": None, "sample": True, "created_at": "2026-11-08T10:00:00+09:00",
        "missions": [
            _m("m1", 1, "최애 곡 스트리밍 1시간", "어디서나", "", None, None, "visit", 60, False, False,
               _rel("개인 활동 미션", "2026-11-08", "코스 작성자")),
            _m("m2", 2, "응원법 영상 따라 하기", "어디서나", "", None, None, "photo", 15, True, False,
               _rel("개인 활동 미션", "2026-11-08", "코스 작성자")),
        ],
    },
    {
        "id": "course-combo-1", "title": "불닭 들기름 막국수 최애 조합",
        "category": "dukku", "subcategory": "combo", "artist": "예시 최애",
        "creator": {"name": "먹방덕", "badge": "성덕 Lv.1"},
        "summary": "최애가 해 먹은 조합 그대로.", "event_id": None, "performance_id": None,
        "event_period": None, "sample": True, "created_at": "2026-11-09T10:00:00+09:00",
        "missions": [
            _m("m1", 1, "재료 사기 (불닭, 들기름, 막국수)", "동네 마트", "", None, None, "goods", 30, False, False,
               _rel("방송에서 언급한 조합", "2026-11-09", "코스 작성자 (제휴 아님)")),
            _m("m2", 2, "조합대로 만들어 먹기", "집", "", None, None, "eat", 25, False, False,
               _rel("방송에서 언급한 조합", "2026-11-09", "코스 작성자 (제휴 아님)")),
        ],
    },
]

NOTICES = [
    {"id": "N1", "event_id": "EV-DEMO-01", "mission_id": "m2", "date": "2026-11-12",
     "source": "주최 공지 · 카페 라라 안내 (예시)", "address": "서울 송파구 방이동 2-2",
     "text": "포토존에서는 사진 촬영이 가능합니다. 다른 방문객 보호를 위해 영상 촬영은 불가하며 삼각대 사용도 제한됩니다."},
    {"id": "N2", "event_id": "EV-DEMO-01", "mission_id": "m2", "date": "2026-11-16",
     "source": "주최 공지 업데이트 · 카페 라라 (예시)", "address": "서울 송파구 방이동 2-2",
     "text": "11월 16일부터 포토존 영상 촬영은 15초 이내에 한하여 허용합니다."},
    {"id": "N3", "event_id": "EV-DEMO-01", "mission_id": "m1", "date": "2026-11-12",
     "source": "주최 공지 · 카페 모모 안내 (예시)", "address": "서울 송파구 방이동 1-1",
     "text": "1인 1음료 주문 시 컵홀더 1개를 증정합니다. 소진 시 조기 종료될 수 있으며 대기 줄이 길 수 있습니다."},
    {"id": "N4", "event_id": "EV-DEMO-01", "mission_id": "m4", "date": "2026-11-12",
     "source": "주최 공지 · 카페 두두 안내 (예시)", "address": "서울 송파구 방이동 4-4",
     "text": "특전은 하루 200명 선착순이며 소진 시 포토카드 교환으로 대체됩니다. 매장 내 사진 촬영은 가능합니다."},
    {"id": "N5", "event_id": "EV-DEMO-01", "mission_id": "m3", "date": "2026-11-12",
     "source": "장소 공식 안내 · 책방 하나 (예시)", "address": "서울 송파구 방이동 3-3",
     "text": "방명록은 상시 비치되어 있으며 운영 시간은 11시부터 20시입니다. 매장 안 촬영은 책 표지를 제외하고 가능합니다."},
]

CALENDAR_EVENTS = [  # 로컬 일정 저장소 시드 (동의한 일정의 점유 시간만 판단에 사용)
    {"id": "cal-1", "plan_id": None, "title": "치과 예약", "date": "2026-11-21",
     "start_time": "10:00", "end_time": "11:00", "source": "local"},
]
