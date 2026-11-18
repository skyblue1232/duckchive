"""커뮤니티 초기 데이터 (처음 한 번만). 회원·글은 시연용으로 만든 것이며 비밀번호는 'duckduck'.

드라마·영화 작품명은 가상이다. 화면에는 따로 표시하지 않는다.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from ..db import dumps, tx
from ..domain import categories as cats
from .auth import hash_password
from .posts import BOARD_BY_ID, _clean_payload, ensure_boards

USERS = [
    ("u-toma", "tomaduck", "토마덕", "생카 투어 전문 · 성덕 Lv.3"),
    ("u-hangang", "hangang_sunset", "한강노을", "성지순례 기록 중"),
    ("u-ramen", "summit_ramen", "정상라면", "산 정상에서 컵라면 먹는 덕후"),
    ("u-dramafan", "drama_spot", "촬영지헌터", "드라마·영화 촬영지만 찾아다녀요"),
    ("u-photo", "photocard_kim", "포카교환소", "포카 교환은 쪽지로"),
    ("u-new", "newbie_duck", "입덕3일차", "아직 모르는 게 많아요"),
    ("u-combo", "combo_master", "조합장인", "최애 조합 먹기 장인"),
    ("u-trip", "duck_trip", "원정덕", "주말마다 원정 가요"),
]

EXTRA_COURSES = [
    {"id": "course-sungji-drama", "title": "드라마 속 골목 · 계단 키스신 성지", "category": "tour", "subcategory": "filming",
     "artist": "드라마 '여름의 끝'", "creator": {"name": "촬영지헌터", "badge": "성덕 Lv.2"},
     "summary": "2화 계단 장면부터 마지막 화 버스정류장까지 반나절 코스.",
     "missions": [("계단 장면 같은 구도로 찍기", "이화 벽화마을 계단", "photo", 25),
                  ("주인공 단골 분식집 떡볶이", "분식 하나", "eat", 30),
                  ("마지막 화 버스정류장 인증", "낙산공원 정류장", "photo", 15)]},
    {"id": "course-movie-busan", "title": "영화 촬영지 원정 · 부산 하루", "category": "course", "subcategory": "trip",
     "artist": "영화 '파도 너머'", "creator": {"name": "원정덕", "badge": "원정러"},
     "summary": "KTX 당일치기. 해변 엔딩 장면과 포스터 속 카페를 한 번에.",
     "missions": [("엔딩 해변에서 같은 포즈", "청사포 해변", "photo", 40),
                  ("포스터 카페 창가 자리", "카페 파도", "visit", 50),
                  ("극 중 국밥집", "국밥 한 그릇", "eat", 40)]},
    {"id": "course-summit-ramen", "title": "북한산 정상 라면 챌린지 코스", "category": "challenge", "subcategory": "day", "duration_label": "하루",
     "artist": "응원봉 들고 등산", "creator": {"name": "정상라면", "badge": "챌린저"},
     "summary": "응원봉 들고 정상 인증 → 하산 후 최애가 먹은 라면집.",
     "missions": [("등산로 입구 단체 인증", "북한산성 탐방지원센터", "photo", 10),
                  ("정상에서 응원봉 인증", "백운대", "photo", 20),
                  ("최애 라면집 같은 메뉴", "라면 한 그릇", "eat", 30)]},
    {"id": "course-mv-seongsu", "title": "뮤비 속 성수 골목 3곳", "category": "tour", "subcategory": "sungji",
     "artist": "아이브", "creator": {"name": "한강노을", "badge": "성지러"},
     "summary": "뮤비 1절·2절·후렴 장소를 걸어서 40분 안에.",
     "missions": [("1절 벽돌담 앞", "성수 벽돌골목", "photo", 15),
                  ("2절 카페 창가", "카페 성수", "visit", 30),
                  ("후렴 옥상 뷰", "옥상 전망대", "photo", 15)]},
    {"id": "course-year-saengka", "title": "1년 동안 매달 최애 생카 한 곳", "category": "challenge", "subcategory": "long",
     "duration_label": "12개월", "artist": "한로로", "creator": {"name": "원정덕", "badge": "원정러"},
     "summary": "한 달에 한 번, 다른 동네 생카를 찾아 컵홀더 12종 모으기.",
     "missions": [("1월 · 첫 생카 인증", "카페 모모", "goods", 40),
                  ("6월 · 반년 기념 방명록", "책방 하나", "message", 30),
                  ("12월 · 컵홀더 12종 인증샷", "집", "photo", 10)]},
    {"id": "course-sonminsu-airport", "title": "최애 공항 패션 손민수", "category": "dukku", "subcategory": "sonminsu",
     "artist": "아이브", "creator": {"name": "포카교환소", "badge": "손민수러"},
     "summary": "출국길 착장 그대로: 후드·버킷햇·스니커즈 맞추고 같은 카페 음료까지.",
     "missions": [("같은 버킷햇 찾기", "편집숍", "goods", 40),
                  ("공항 사진 같은 구도", "공항 출국장", "photo", 15),
                  ("최애가 들고 있던 음료", "공항 카페", "eat", 20)]},
]


@lru_cache(maxsize=1)
def _demo_hash() -> tuple[str, str]:
    # 시드 회원은 같은 비밀번호라 해시 한 번만 계산한다(테스트 속도)
    return hash_password("duckduck", "d0c0ffee" * 4)


def _course_doc(spec: dict, created: str) -> dict:
    ms = []
    for i, (title, place, kind, dwell) in enumerate(spec["missions"], start=1):
        ms.append({"id": f"m{i}", "order": i, "title": title, "place_name": place, "address": "", "lat": None,
                   "lng": None, "kind": kind, "dwell_min": dwell, "optional": i != 1, "event_bound": False,
                   "relation": {"text": "작성자가 직접 등록", "source": "코스 작성자", "checked_at": created[:10]}})
    return {"id": spec["id"], "title": spec["title"],
            **cats.labels(*cats.resolve(spec["category"], spec.get("subcategory"))),
            "duration_label": spec.get("duration_label", ""), "artist": spec["artist"], "creator": spec["creator"],
            "summary": spec["summary"], "event_id": None, "performance_id": None, "event_period": None,
            "sample": True, "created_at": created, "missions": ms}


def _posts(now: datetime):
    d = lambda days, h=0: (now - timedelta(days=days, hours=h)).isoformat()  # noqa: E731
    return [
        # board, user, title, body, payload, courses, anonymous, created
        ("course", "u-toma", "공연 전 생카 4곳 완주했어요 (동선 공유)",
         "17:30 입장인데 13시에 시작해서 여유 있게 다 돌았어요. 카페 라라는 웨이팅 20분 있었고 책방 방명록은 꼭 가세요!",
         {}, ["course-saengka-3"], False, d(1)),
        ("course", "u-hangang", "뮤비 성지 성수 골목 40분 컷",
         "2절 카페는 평일 오전이 한산해요. 옥상은 해 질 녘 추천.", {}, ["course-mv-seongsu", "course-sungji-1"], False, d(2)),
        ("course", "u-combo", "불닭 들기름 막국수 조합 코스 후기", "생각보다 맛있음… 최애 입맛 존중합니다.",
         {}, ["course-combo-1"], False, d(4)),
        ("course", "u-trip", "부산 영화 촬영지 당일치기 원정 코스", "KTX 첫차 타면 해변 엔딩 장면 사람 없을 때 찍을 수 있어요.",
         {}, ["course-movie-busan"], False, d(9)),
        ("challenge", "u-ramen", "[챌린지] 정상 가서 라면 먹기 🍜",
         "응원봉 들고 정상 인증 + 하산해서 최애 라면 먹기. 인증샷은 댓글로!",
         {"goal": "정상 가서 라면 먹기", "duration": "day", "place": "북한산 백운대", "rules": ["응원봉 들고 정상 인증샷", "쓰레기는 모두 되가져오기", "하산 후 라면 인증"],
          "difficulty": 3, "period": "11.15 ~ 11.30", "reward": "정상라면 칭호"}, ["course-summit-ramen"], False, d(1, 3)),
        ("challenge", "u-photo", "[챌린지] 하루에 생카 5곳 돌기", "컵홀더 5종 모으면 성공. 동선 짜는 것도 실력!",
         {"goal": "하루에 생카 5곳", "duration": "day", "place": "서울 어디든", "rules": ["컵홀더 5종 인증", "음료는 최소 2잔만"], "difficulty": 2,
          "period": "생일 주간", "reward": "생카 마스터 배지"}, [], False, d(3)),
        ("challenge", "u-new", "[챌린지] 최애 노래 들으며 한강 5km 걷기", "입덕 기념으로 만들어 봤어요. 같이 걸어요!",
         {"goal": "최애 앨범 한 바퀴 들으며 5km", "duration": "week", "duration_label": "7일 연속", "place": "반포 한강공원", "rules": ["앨범 전곡 재생", "인증은 걸음 수 캡처"],
          "difficulty": 1, "period": "언제든", "reward": ""}, [], False, d(5)),
        ("tour", "u-dramafan", "'여름의 끝' 2화 계단 장면 그 계단",
         "구도는 계단 세 번째 칸에서 위로 올려 찍으면 똑같아요. 주민분들 계시니 조용히!",
         {"tour_type": "filming", "work": "여름의 끝", "work_type": "drama", "scene": "2화 계단 고백 장면", "place_name": "이화 벽화마을 계단",
          "address": "서울 종로구", "tip": "오전 10시 전이 한산"}, ["course-sungji-drama"], False, d(2, 5)),
        ("tour", "u-trip", "영화 '파도 너머' 엔딩 해변", "엔딩 크레딧 직전 장면. 일출 시간 맞추면 색감 그대로예요.",
         {"tour_type": "filming", "work": "파도 너머", "work_type": "movie", "scene": "엔딩 해변 롱테이크", "place_name": "청사포 해변",
          "address": "부산 해운대구", "tip": "일출 30분 전 도착"}, ["course-movie-busan"], False, d(6)),
        ("tour", "u-hangang", "아이브 뮤비 옥상 장소 찾았어요", "후렴 부분 옥상이에요. 입장료가 있어요.",
         {"tour_type": "sungji", "work": "아이브 뮤비", "work_type": "mv", "scene": "후렴 옥상 군무", "place_name": "옥상 전망대",
          "address": "서울 성동구", "tip": "주말 노을 시간 인기"}, [], False, d(12)),
        ("free", "u-new", "생카 처음 가는데 준비물 뭐 챙겨요?", "컵홀더 받으려면 음료 꼭 사야 하나요? 현금도 필요한가요?",
         {}, [], True, d(0, 5)),
        ("free", "u-photo", "포카 교환 구해요 (쪽지 주세요)", "아이브 앨범 포카 A ↔ B 교환 원해요. 쪽지 주세요!", {}, [], False, d(1, 8)),
        ("free", "u-combo", "덕질 가계부 쓰시는 분?", "이번 달 생카만 7만 원 썼네요…", {}, [], True, d(8)),
        # 아래는 뒤에 붙인 글 (COMMENTS 의 인덱스가 바뀌지 않게 끝에 추가)
        ("course", "u-hangang", "한로로 콘서트 날 합정·홍대 동선 공유", "레코드샵에서 앨범 사고, 북카페에서 가사 필사하고 공연장 가면 딱 좋아요.",
         {}, ["course-hanroro-hongdae"], False, d(0, 9)),
        ("course", "u-new", "윤마치 노래 들으며 망원 산책했어요", "노을 질 때 한강에서 앨범 한 바퀴. 혼자 가도 전혀 안 심심해요!",
         {}, ["course-yoonmarch-mangwon"], False, d(1, 12)),
        ("tour", "u-trip", "BTS 부산 성지 하루 코스 다녀왔어요", "바다 앞 정류장은 아침 일찍 가야 사람 없이 찍을 수 있어요.",
         {"tour_type": "sungji", "place_name": "부산 바닷가 정류장", "address": "부산 해운대구", "tip": "오전 8시 전 도착 추천"},
         ["course-bts-busan"], False, d(3, 4)),
        ("challenge", "u-toma", "[챌린지] 매년 6월 13일 데뷔 기념 기록", "해마다 한 가지씩 쌓는 기념일 챌린지. 올해도 같이 해요!",
         {"goal": "데뷔 기념일마다 기록 하나", "duration": "long", "duration_label": "매년", "place": "어디서나",
          "rules": ["정주행 인증", "축하 메시지 한 줄"], "difficulty": 1, "period": "매년 6월 13일", "reward": "기념일 지킴이"},
         ["course-bts-0613"], False, d(6)),
        ("tour", "u-photo", "아이브 성수 팝업 오픈런 후기", "오픈 30분 전에 갔는데 이미 줄이 길었어요. 한정 굿즈는 오전에 거의 품절!",
         {"tour_type": "popup", "place_name": "성수 팝업스토어", "address": "서울 성동구 성수동", "tip": "오픈 1시간 전 도착"},
         ["course-ive-popup"], False, d(0, 20)),
        ("dukku", "u-hangang", "한로로 포카 탑로더 꾸미기 완성", "가사 스티커가 포인트예요. 재료는 문구점에서 만 원 안쪽!",
         {"kind": "deco", "target": "포카 탑로더 & 키링", "source": "공연 날 받은 포카",
          "items": ["탑로더", "가사 스티커", "비즈 키링", "리본"], "tip": "스티커는 탑로더 안쪽에 붙이면 안 떨어져요"},
         ["course-hanroro-deco"], False, d(2)),
        ("dukku", "u-combo", "최애 라이브 방송 속 불닭 들기름 막국수 재현",
         "비율은 불닭소스 1 : 들기름 2. 김가루 듬뿍이 포인트예요. 생각보다 고소함!",
         {"kind": "combo", "target": "불닭 들기름 막국수", "source": "11월 3일 라이브 방송",
          "items": ["메밀면 1인분", "불닭소스 1큰술", "들기름 2큰술", "김가루", "통깨"], "tip": "면은 찬물에 두 번 헹구기"},
         ["course-combo-1"], False, d(1, 2)),
        ("dukku", "u-photo", "공항 패션 손민수 완료 (버킷햇 찾음)", "똑같은 버킷햇 찾느라 편집숍 세 군데 돌았어요. 음료까지 맞춤!",
         {"kind": "sonminsu", "target": "출국길 공항 패션", "source": "공항 사진",
          "items": ["검정 후드", "베이지 버킷햇", "흰 스니커즈", "아이스 바닐라라떼"], "tip": "버킷햇은 편집숍 온라인 재고 먼저 확인"},
         ["course-sonminsu-airport"], False, d(2, 6)),
        ("challenge", "u-trip", "[챌린지] 1년 동안 매달 생카 한 곳 (12개월)", "한 달에 한 번이라 부담 없어요. 같이 1년 채워요!",
         {"goal": "매달 최애 생카 한 곳", "duration": "long", "duration_label": "12개월", "place": "전국 어디든",
          "rules": ["달마다 컵홀더 인증", "같은 카페는 한 번만"], "difficulty": 2, "period": "2026.01 ~ 2026.12", "reward": "연간 생카러"},
         ["course-year-saengka"], False, d(4)),
    ]


COMMENTS = [
    (0, "u-new", "동선 진짜 깔끔하네요 담아 갑니다!", True), (0, "u-photo", "카페 라라 웨이팅 정보 감사해요", False),
    (0, "u-toma", "다들 즐덕하세요~", False), (4, "u-trip", "저 참여합니다 다음 주 토요일!", False),
    (4, "u-hangang", "정상에서 라면 물은 어떻게 끓여요?", True), (4, "u-ramen", "보온병에 뜨거운 물 담아 가요!", False),
    (7, "u-hangang", "구도 팁 최고예요", False), (7, "u-new", "주민분들 배려 꼭!", True),
    (10, "u-toma", "현금은 거의 필요 없어요. 음료 구매 시 증정이 대부분!", False), (10, "u-photo", "에코백 하나 챙기면 좋아요", True),
    (1, "u-dramafan", "옥상 노을 시간 꿀팁 감사", False), (8, "u-hangang", "일출 30분 전이 포인트군요", False),
]


def seed_community_if_empty() -> None:
    ensure_boards()
    with tx() as c:
        if c.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            return
        now = datetime.now(timezone.utc)
        h, salt = _demo_hash()
        for uid, username, nick, bio in USERS:
            c.execute("INSERT INTO users(id,username,nickname,password_hash,salt,bio,created_at) VALUES(?,?,?,?,?,?,?)",
                      (uid, username, nick, h, salt, bio, (now - timedelta(days=30)).isoformat()))
        for i, spec in enumerate(EXTRA_COURSES):
            doc = _course_doc(spec, (now - timedelta(days=10 + i)).isoformat())
            author = next(u[0] for u in USERS if u[2] == spec["creator"]["name"])
            c.execute("INSERT OR IGNORE INTO courses(id,data,created_at,author_id) VALUES(?,?,?,?)",
                      (doc["id"], dumps(doc), doc["created_at"], author))
        rnd = random.Random(7)
        uids = [u[0] for u in USERS]
        post_ids = []
        for board, uid, title, body, payload, cids, anon, created in _posts(now):
            ptype = BOARD_BY_ID[board]["post_type"]
            cur = c.execute("""INSERT INTO posts(board_id,user_id,type,title,body,payload,anonymous,views,created_at,updated_at)
                               VALUES(?,?,?,?,?,?,?,?,?,?)""",
                            (board, uid, ptype, title, body, dumps(_clean_payload(ptype, payload)), int(anon),
                             rnd.randint(20, 400), created, created))
            pid = cur.lastrowid
            post_ids.append(pid)
            c.executemany("INSERT INTO post_courses VALUES(?,?,?)", [(pid, cid, k) for k, cid in enumerate(cids)])
            others = [u for u in uids if u != uid]
            for liker in rnd.sample(others, rnd.randint(1, len(others))):
                c.execute("INSERT INTO post_likes VALUES(?,?,?)", (pid, liker, created))
            if cids:
                for saver in rnd.sample(others, rnd.randint(0, 4)):
                    c.execute("INSERT INTO post_saves VALUES(?,?,?)", (pid, saver, created))
                    c.executemany("INSERT OR IGNORE INTO saved_courses VALUES(?,?,?,?)", [(saver, cid, pid, created) for cid in cids])
            if ptype == "challenge":
                for j, joiner in enumerate(rnd.sample(others, rnd.randint(2, 6))):
                    c.execute("INSERT INTO challenge_joins VALUES(?,?,?,?)", (pid, joiner, "done" if j % 2 == 0 else "joined", created))
        for idx, uid, body, anon in COMMENTS:
            pid = post_ids[idx]
            c.execute("INSERT INTO comments(post_id,user_id,parent_id,body,anonymous,deleted,created_at) VALUES(?,?,?,?,?,0,?)",
                      (pid, uid, None, body, int(anon), now.isoformat()))
        # 답글 예시: '정상에서 라면 물은…' 에 글쓴이 답글
        q = c.execute("SELECT id FROM comments WHERE body LIKE '정상에서 라면%'").fetchone()
        a = c.execute("SELECT id FROM comments WHERE body LIKE '보온병%'").fetchone()
        if q and a:
            c.execute("UPDATE comments SET parent_id=? WHERE id=?", (q[0], a[0]))
        for s, r, body, mins in [("u-photo", "u-toma", "안녕하세요! 생카 동선 보고 쪽지 드려요 :)", 50),
                                 ("u-toma", "u-photo", "넵 반가워요! 궁금한 거 있으세요?", 45),
                                 ("u-photo", "u-toma", "카페 라라 몇 시쯤 가셨어요?", 40),
                                 ("u-new", "u-toma", "입덕 3일차인데 코스 따라가도 될까요?", 10)]:
            c.execute("INSERT INTO messages(sender_id,receiver_id,body,created_at,read_at) VALUES(?,?,?,?,?)",
                      (s, r, body, (now - timedelta(minutes=mins)).isoformat(),
                       None if r == "u-toma" and mins <= 40 else now.isoformat()))
