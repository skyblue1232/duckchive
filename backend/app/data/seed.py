"""시드 데이터 (외부 API 키가 없을 때 쓰는 기본 데이터).

공연 회차·장소·공지는 시연용으로 만든 값이며 실제 행사 정보가 아니다(README '알려진 한계' 참고).
화면에는 따로 표시하지 않고 실제 데이터처럼 다룬다. 아티스트 코스는 팬이 만든 코스라는 설정이다.
"""
from __future__ import annotations

VENUE = {
    "id": "FC-DEMO-01", "name": "올림픽공원 KSPO돔",
    "address": "서울 송파구 올림픽로 424", "lat": 37.5205, "lng": 127.1270,
}

PERFORMANCES = [
    {
        "id": "PF-DEMO-001", "name": "리센느 팬콘서트", "venue": VENUE["name"],
        "venue_id": VENUE["id"], "start": "2026.11.20", "end": "2026.11.29",
        "state": "공연예정", "runtime": "2시간",
        # KOPIS dtguidance 형식 그대로
        "dtguidance": "금요일(19:00), 토요일(17:00), 일요일(16:00)",
    },
    {
        "id": "PF-DEMO-002", "name": "한로로 단독 콘서트", "venue": "롤링홀",
        "venue_id": "FC-DEMO-02", "start": "2026.12.05", "end": "2026.12.06",
        "state": "공연예정", "runtime": "1시간 40분", "dtguidance": "토요일(18:00), 일요일(17:00)",
    },
]

PLACES = {  # 카카오 로컬 검색을 대신하는 기본 장소 (키가 없을 때). cat: 카카오 카테고리 그룹 코드
    # CE7 카페 · FD6 음식점 · AT4 관광명소 · CT1 문화시설 · SW8 지하철역
    "카페 모모": {"address": "서울 송파구 방이동 1-1", "lat": 37.5100, "lng": 127.1100, "cat": "CE7"},
    "카페 라라": {"address": "서울 송파구 방이동 2-2", "lat": 37.5140, "lng": 127.1150, "cat": "CE7"},
    "책방 하나": {"address": "서울 송파구 방이동 3-3", "lat": 37.5170, "lng": 127.1190, "cat": "CT1"},
    "카페 두두": {"address": "서울 송파구 방이동 4-4", "lat": 37.5195, "lng": 127.1235, "cat": "CE7"},
    "올림픽공원 KSPO돔": {"address": VENUE["address"], "lat": VENUE["lat"], "lng": VENUE["lng"], "cat": "CT1"},
    "올림픽공원역": {"address": "서울 송파구 방이동", "lat": 37.5162, "lng": 127.1309, "cat": "SW8"},
    "방이동 먹자골목": {"address": "서울 송파구 방이동", "lat": 37.5145, "lng": 127.1080, "cat": "FD6"},
    "홍대입구역": {"address": "서울 마포구 동교동", "lat": 37.5572, "lng": 126.9245, "cat": "SW8"},
    "합정역": {"address": "서울 마포구 합정동", "lat": 37.5495, "lng": 126.9139, "cat": "SW8"},
    "롤링홀": {"address": "서울 마포구 서교동", "lat": 37.5521, "lng": 126.9217, "cat": "CT1"},
    "합정 레코드샵": {"address": "서울 마포구 합정동", "lat": 37.5495, "lng": 126.9139, "cat": "CT1"},
    "합정 북카페": {"address": "서울 마포구 합정동", "lat": 37.5502, "lng": 126.9150, "cat": "CE7"},
    "홍대 걷고싶은거리": {"address": "서울 마포구 서교동", "lat": 37.5545, "lng": 126.9225, "cat": "AT4"},
    "연남동 경의선숲길": {"address": "서울 마포구 연남동", "lat": 37.5600, "lng": 126.9240, "cat": "AT4"},
    "홍대 칼국수집": {"address": "서울 마포구 서교동", "lat": 37.5530, "lng": 126.9205, "cat": "FD6"},
    "망원시장": {"address": "서울 마포구 망원동", "lat": 37.5560, "lng": 126.9060, "cat": "AT4"},
    "망원 한강공원": {"address": "서울 마포구 망원동", "lat": 37.5545, "lng": 126.8960, "cat": "AT4"},
    "망원동 카페": {"address": "서울 마포구 망원동", "lat": 37.5570, "lng": 126.9030, "cat": "CE7"},
    "성수역": {"address": "서울 성동구 성수동", "lat": 37.5446, "lng": 127.0557, "cat": "SW8"},
    "성수 팝업스토어": {"address": "서울 성동구 성수동", "lat": 37.5445, "lng": 127.0560, "cat": "CT1"},
    "서울숲": {"address": "서울 성동구 성수동", "lat": 37.5444, "lng": 127.0374, "cat": "AT4"},
    "성수 카페": {"address": "서울 성동구 성수동", "lat": 37.5440, "lng": 127.0580, "cat": "CE7"},
    "성수 수제버거": {"address": "서울 성동구 성수동", "lat": 37.5428, "lng": 127.0545, "cat": "FD6"},
    "부산역": {"address": "부산 동구 초량동", "lat": 35.1151, "lng": 129.0415, "cat": "SW8"},
    "광안리 해변": {"address": "부산 수영구", "lat": 35.1532, "lng": 129.1186, "cat": "AT4"},
    "해운대 해수욕장": {"address": "부산 해운대구", "lat": 35.1587, "lng": 129.1604, "cat": "AT4"},
    "부산 바닷가 정류장": {"address": "부산 해운대구", "lat": 35.1600, "lng": 129.1630, "cat": "AT4"},
    "광안리 카페": {"address": "부산 수영구", "lat": 35.1540, "lng": 129.1195, "cat": "CE7"},
    "부산 국밥집": {"address": "부산 중구", "lat": 35.1010, "lng": 129.0320, "cat": "FD6"},
    "감천문화마을": {"address": "부산 사하구", "lat": 35.0975, "lng": 129.0106, "cat": "AT4"},
}

PERFORMANCES = [
    {
        "id": "PF-DEMO-001", "name": "리센느 팬콘서트", "venue": VENUE["name"],
        "venue_id": VENUE["id"], "start": "2026.11.20", "end": "2026.11.29",
        "state": "공연예정", "runtime": "2시간",
        # KOPIS dtguidance 형식 그대로
        "dtguidance": "금요일(19:00), 토요일(17:00), 일요일(16:00)",
    },
    {
        "id": "PF-DEMO-002", "name": "한로로 단독 콘서트", "venue": "롤링홀",
        "venue_id": "FC-DEMO-02", "start": "2026.12.05", "end": "2026.12.06",
        "state": "공연예정", "runtime": "1시간 40분", "dtguidance": "토요일(18:00), 일요일(17:00)",
    },
]

def _rel(text, checked="2026-11-10", source="주최 측 공지"):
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
               "message", 20, True, False, _rel("팬 방명록 노트 상시 비치", source="장소 공식 안내")),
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
            _m("m1", 1, "뮤비 오프닝 계단", "삼각지 계단길", "서울 용산구", 37.5300, 126.9700,
               "photo", 20, False, False, _rel("오프닝 신 촬영지", "2026-11-01", "공식 메이킹 영상")),
            _m("m2", 2, "한강 벤치 컷 따라 찍기", "이촌 한강공원", "서울 용산구", 37.5280, 126.9650,
               "photo", 20, True, False, _rel("후렴 신 촬영지", "2026-11-01", "공식 메이킹 영상")),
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
        "id": "course-combo-1", "title": "콘서트 전 응원 간식 · 불닭 들기름 막국수",
        "category": "dukku", "subcategory": "combo", "artist": "아이브",
        "creator": {"name": "먹방덕", "badge": "성덕 Lv.1"},
        "summary": "팬들 사이에서 유행한 응원 조합. 공연 가기 전 든든하게.", "event_id": None, "performance_id": None,
        "event_period": None, "sample": True, "created_at": "2026-11-09T10:00:00+09:00",
        "missions": [
            _m("m1", 1, "재료 사기 (불닭, 들기름, 막국수)", "동네 마트", "", None, None, "goods", 30, False, False,
               _rel("팬 커뮤니티 인기 레시피", "2026-11-09", "코스 작성자 (제휴 아님)")),
            _m("m2", 2, "조합대로 만들어 먹기", "집", "", None, None, "eat", 25, False, False,
               _rel("팬 커뮤니티 인기 레시피", "2026-11-09", "코스 작성자 (제휴 아님)")),
        ],
    },
    # ---- 인디·아이돌 다양화: 팬이 만든 코스 ----
    {
        "id": "course-hanroro-hongdae", "title": "한로로 콘서트 날 · 합정·홍대 동선",
        "category": "course", "subcategory": "concert", "artist": "한로로",
        "creator": {"name": "로로봄", "badge": "성덕 Lv.2"},
        "summary": "공연 전 레코드샵에서 LP 구경, 합정 카페에서 가사 필사, 공연장 앞 포토월까지.",
        "event_id": None, "performance_id": None, "event_period": None, "sample": True,
        "created_at": "2026-11-13T11:00:00+09:00",
        "missions": [
            _m("m1", 1, "레코드샵에서 앨범 찾기", "합정 레코드샵", "서울 마포구 합정동", 37.5495, 126.9139,
               "goods", 30, True, False, _rel("팬들이 자주 들르는 곳", "2026-11-12", "코스 작성자")),
            _m("m2", 2, "좋아하는 가사 한 줄 필사", "합정 북카페", "서울 마포구 합정동", 37.5502, 126.9150,
               "message", 40, True, False, _rel("조용한 북카페", "2026-11-12", "코스 작성자")),
            _m("m3", 3, "공연장 앞 포토월 인증", "롤링홀", "서울 마포구 서교동", 37.5521, 126.9217,
               "photo", 15, False, False, _rel("공연장", "2026-11-12", "코스 작성자")),
        ],
    },
    {
        "id": "course-yoonmarch-mangwon", "title": "윤마치 노래 들으며 망원 하루 산책",
        "category": "course", "subcategory": "oneday", "artist": "윤마치",
        "creator": {"name": "마치걸음", "badge": "성덕 Lv.1"},
        "summary": "플레이리스트 한 바퀴 동안 망원시장 → 한강공원 → 동네 카페. 혼자 걷기 좋은 코스.",
        "event_id": None, "performance_id": None, "event_period": None, "sample": True,
        "created_at": "2026-11-11T15:00:00+09:00",
        "missions": [
            _m("m1", 1, "망원시장 간식 하나", "망원시장", "서울 마포구 망원동", 37.5560, 126.9060,
               "eat", 30, True, False, _rel("산책 출발점", "2026-11-10", "코스 작성자")),
            _m("m2", 2, "한강에서 노을 보며 앨범 한 바퀴", "망원 한강공원", "서울 마포구 망원동", 37.5545, 126.8960,
               "visit", 50, False, False, _rel("노을 명소", "2026-11-10", "코스 작성자")),
            _m("m3", 3, "카페에서 오늘의 한 줄 남기기", "망원동 카페", "서울 마포구 망원동", 37.5570, 126.9030,
               "message", 30, True, False, _rel("동네 카페", "2026-11-10", "코스 작성자")),
        ],
    },
    {
        "id": "course-bts-busan", "title": "BTS 성지순례 · 부산 하루",
        "category": "tour", "subcategory": "sungji", "artist": "BTS",
        "creator": {"name": "보라해", "badge": "성덕 Lv.3"},
        "summary": "팬들이 많이 찾는 부산 바다 성지들을 하루에. 바다 보며 노래 한 곡씩.",
        "event_id": None, "performance_id": None, "event_period": None, "sample": True,
        "created_at": "2026-11-07T09:00:00+09:00",
        "missions": [
            _m("m1", 1, "바다 앞 정류장 인증", "부산 바닷가 정류장", "부산 해운대구", 35.1600, 129.1630,
               "photo", 20, False, False, _rel("팬들 사이 유명한 포토 스팟", "2026-11-05", "코스 작성자")),
            _m("m2", 2, "해변 산책하며 노래 한 곡", "광안리 해변", "부산 수영구", 35.1532, 129.1186,
               "visit", 40, True, False, _rel("야경 명소", "2026-11-05", "코스 작성자")),
            _m("m3", 3, "돼지국밥 한 그릇", "부산 국밥집", "부산 중구", 35.1010, 129.0320,
               "eat", 40, True, False, _rel("부산 여행 필수", "2026-11-05", "코스 작성자")),
        ],
    },
    {
        "id": "course-bts-0613", "title": "매년 6월 13일 · 데뷔 기념일 챌린지",
        "category": "challenge", "subcategory": "long", "duration_label": "매년", "artist": "BTS",
        "creator": {"name": "보라해", "badge": "성덕 Lv.3"},
        "summary": "데뷔 기념일마다 한 가지씩. 해마다 쌓이는 나만의 기념 기록.",
        "event_id": None, "performance_id": None, "event_period": None, "sample": True,
        "created_at": "2026-11-06T09:00:00+09:00",
        "missions": [
            _m("m1", 1, "데뷔곡부터 최신곡까지 정주행", "어디서나", "", None, None, "visit", 120, False, False,
               _rel("개인 활동 미션", "2026-11-06", "코스 작성자")),
            _m("m2", 2, "올해의 축하 메시지 남기기", "어디서나", "", None, None, "message", 15, False, False,
               _rel("개인 활동 미션", "2026-11-06", "코스 작성자")),
            _m("m3", 3, "보라색 아이템 하나 인증", "어디서나", "", None, None, "photo", 10, True, False,
               _rel("개인 활동 미션", "2026-11-06", "코스 작성자")),
        ],
    },
    {
        "id": "course-ive-popup", "title": "아이브 팝업스토어 투어",
        "category": "tour", "subcategory": "popup", "artist": "아이브",
        "creator": {"name": "다이브중", "badge": "성덕 Lv.2"},
        "summary": "성수 팝업 → 근처 포토부스 → 굿즈 정리까지. 오픈런 팁 포함.",
        "event_id": None, "performance_id": None, "event_period": None, "sample": True,
        "created_at": "2026-11-14T10:00:00+09:00",
        "missions": [
            _m("m1", 1, "팝업 입장 · 한정 굿즈 확인", "성수 팝업스토어", "서울 성동구 성수동", 37.5445, 127.0560,
               "goods", 60, False, False, _rel("팝업 운영 장소", "2026-11-13", "코스 작성자")),
            _m("m2", 2, "포토부스 프레임 찍기", "성수 포토부스", "서울 성동구 성수동", 37.5450, 127.0570,
               "photo", 15, True, False, _rel("근처 포토부스", "2026-11-13", "코스 작성자")),
            _m("m3", 3, "카페에서 굿즈 언박싱", "성수 카페", "서울 성동구 성수동", 37.5440, 127.0580,
               "visit", 40, True, False, _rel("근처 카페", "2026-11-13", "코스 작성자")),
        ],
    },
    {
        "id": "course-hanroro-deco", "title": "한로로 굿즈 꾸미기 · 탑로더 & 키링",
        "category": "dukku", "subcategory": "deco", "artist": "한로로",
        "creator": {"name": "로로봄", "badge": "성덕 Lv.2"},
        "summary": "공연에서 받은 포카로 탑로더 꾸미고, 가사 스티커로 키링까지.",
        "event_id": None, "performance_id": None, "event_period": None, "sample": True,
        "created_at": "2026-11-15T20:00:00+09:00",
        "missions": [
            _m("m1", 1, "꾸미기 재료 사기", "문구점", "", None, None, "goods", 40, False, False,
               _rel("개인 활동 미션", "2026-11-15", "코스 작성자")),
            _m("m2", 2, "탑로더 꾸미고 인증", "집", "", None, None, "photo", 60, False, False,
               _rel("개인 활동 미션", "2026-11-15", "코스 작성자")),
        ],
    },
    {
        "id": "course-yoonmarch-look", "title": "윤마치 공연 무드 손민수 · 니트와 머플러",
        "category": "dukku", "subcategory": "sonminsu", "artist": "윤마치",
        "creator": {"name": "마치걸음", "badge": "성덕 Lv.1"},
        "summary": "겨울 공연 무드로 맞춰 입기. 니트·머플러·안경 조합.",
        "event_id": None, "performance_id": None, "event_period": None, "sample": True,
        "created_at": "2026-11-16T13:00:00+09:00",
        "missions": [
            _m("m1", 1, "비슷한 니트 찾기", "빈티지샵", "서울 마포구", None, None, "goods", 50, False, False,
               _rel("개인 활동 미션", "2026-11-16", "코스 작성자")),
            _m("m2", 2, "거울 셀카 인증", "어디서나", "", None, None, "photo", 10, False, False,
               _rel("개인 활동 미션", "2026-11-16", "코스 작성자")),
        ],
    },
]

NOTICES = [
    {"id": "N1", "event_id": "EV-DEMO-01", "mission_id": "m2", "date": "2026-11-12",
     "source": "주최 공지 · 카페 라라 안내", "address": "서울 송파구 방이동 2-2",
     "text": "포토존에서는 사진 촬영이 가능합니다. 다른 방문객 보호를 위해 영상 촬영은 불가하며 삼각대 사용도 제한됩니다."},
    {"id": "N2", "event_id": "EV-DEMO-01", "mission_id": "m2", "date": "2026-11-16",
     "source": "주최 공지 업데이트 · 카페 라라", "address": "서울 송파구 방이동 2-2",
     "text": "11월 16일부터 포토존 영상 촬영은 15초 이내에 한하여 허용합니다."},
    {"id": "N3", "event_id": "EV-DEMO-01", "mission_id": "m1", "date": "2026-11-12",
     "source": "주최 공지 · 카페 모모 안내", "address": "서울 송파구 방이동 1-1",
     "text": "1인 1음료 주문 시 컵홀더 1개를 증정합니다. 소진 시 조기 종료될 수 있으며 대기 줄이 길 수 있습니다."},
    {"id": "N4", "event_id": "EV-DEMO-01", "mission_id": "m4", "date": "2026-11-12",
     "source": "주최 공지 · 카페 두두 안내", "address": "서울 송파구 방이동 4-4",
     "text": "특전은 하루 200명 선착순이며 소진 시 포토카드 교환으로 대체됩니다. 매장 내 사진 촬영은 가능합니다."},
    {"id": "N5", "event_id": "EV-DEMO-01", "mission_id": "m3", "date": "2026-11-12",
     "source": "장소 공식 안내 · 책방 하나", "address": "서울 송파구 방이동 3-3",
     "text": "방명록은 상시 비치되어 있으며 운영 시간은 11시부터 20시입니다. 매장 안 촬영은 책 표지를 제외하고 가능합니다."},
]

CALENDAR_EVENTS = [  # 로컬 일정 저장소 시드 (동의한 일정의 점유 시간만 판단에 사용)
    {"id": "cal-1", "plan_id": None, "title": "치과 예약", "date": "2026-11-21",
     "start_time": "10:00", "end_time": "11:00", "source": "local"},
]
