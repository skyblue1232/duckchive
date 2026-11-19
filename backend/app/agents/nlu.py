"""규칙 기반 한국어 조건 추출 (F3005). LLM이 있으면 결과를 보강하지만, 없을 때도 동작한다.

뽑지 못한 조건은 임의로 채우지 않고 None으로 비워 둔다.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

WD = "월화수목금토일"
INTENTS = ("plan_before_show", "adjust_course", "check_next_week", "notice_qa", "live_replan",
           "confirm_plan", "register_calendar", "route_guide", "nearby", "trip_suggest", "smalltalk")
TRAVEL_INTENTS = {"route_guide", "nearby", "trip_suggest"}

# ---- 길찾기·주변·여행: 장소 이름 뽑기 (조사·지시어 제거) ----
_PARTICLE = re.compile(r"(에서|으로|로|까지|에|은|는|이|가|을|를|의|쪽|근처|주변)$")
_STOPWORDS = {"여기", "거기", "저기", "이번", "오늘", "내일", "주말", "당일", "이", "그", "우리", "나", "저", "제가", "혼자", "같이"}
CATEGORY_WORDS = [("cafe", r"카페|커피|디저트"), ("food", r"맛집|밥|식당|먹을|점심|저녁|술집|음식"),
                  ("subway", r"지하철역|가까운\s*역|역\s*어디"), ("culture", r"전시|박물관|미술관|문화시설"),
                  ("tour", r"가볼|볼거리|관광|명소|놀\s*곳|구경|산책")]


def _clean_place(w: str | None) -> str | None:
    if not w:
        return None
    w = w.strip(" ?!.,~")
    for _ in range(2):
        if len(w) <= 3 and w.endswith("로") and not w.endswith("으로"):   # 종로·을지로 같은 지명은 조사 '로'가 아니다
            break
        w = _PARTICLE.sub("", w).strip()
    return None if (len(w) < 2 or w in _STOPWORDS) else w


def parse_route_places(text: str) -> tuple[str | None, str | None]:
    """'홍대입구역에서 롤링홀까지 어떻게 가?' → (홍대입구역, 롤링홀). 출발지가 없으면 (None, 목적지)."""
    m = re.search(r"(\S+?)\s*에서\s+(\S+?)(?:까지|으로|로)?\s*(?:어떻게|가는|가려면|가면|갈|이동|몇\s*분|얼마)", text) or         re.search(r"(\S+?)\s*에서\s+(\S+?)(?:까지|으로|로)(?=\s|$|\?)", text)
    if m:
        return _clean_place(m[1]), _clean_place(m[2])
    m = re.search(r"(\S+?)\s*(?:까지|으로|로|에)?\s*(?:어떻게\s*가|가는\s*(?:길|법|방법)|가려면)", text)
    return None, _clean_place(m[1]) if m else None


def parse_anchor(text: str) -> str | None:
    m = re.search(r"(\S+?)\s*(?:근처|주변|가까이|가까운\s*곳)", text)
    if m:
        return _clean_place(m[1])
    m = re.match(r"\s*(\S+?)\s+(?:\S+\s+)?(?:카페|커피|디저트|맛집|밥집|식당|술집|전시|박물관|미술관)", text)
    return _clean_place(m[1]) if m else None


def parse_category(text: str) -> str | None:
    for cat, pat in CATEGORY_WORDS:
        if re.search(pat, text):
            return cat
    return None


def parse_area(text: str) -> str | None:
    m = re.search(r"(\S+)\s+(?:당일치기|반나절|하루\s*코스|하루|여행|데이트|놀\s*(?:곳|코스|만한)|놀거리|볼거리|할거리|갈\s*만한|가볼\s*만한|코스|일정\s*(?:추천|짜))", text)
    return _clean_place(m[1]) if m else None


def parse_transport(text: str) -> str | None:
    if re.search(r"대중교통|지하철|버스|전철", text):
        return "transit"
    if re.search(r"걸어|도보|걷", text):
        return "walk"
    return None

_KW = {  # 미션 종류 키워드 → kind
    "포토존": "photo", "사진": "photo", "방명록": "message", "메시지": "message",
    "컵홀더": "goods", "특전": "goods", "굿즈": "goods", "포토카드": "goods",
}


def _hm(h: int, m: int) -> str:
    return f"{h:02d}:{m:02d}"


def parse_date(text: str, today: date) -> str | None:
    m = re.search(r"(20\d{2})[-./](\d{1,2})[-./](\d{1,2})", text)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3])).isoformat()
    m = re.search(r"(\d{1,2})\s*월\s*(\d{1,2})\s*일", text) or re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)", text)
    if m:
        mo, d = int(m[1]), int(m[2])
        try:
            cand = date(today.year, mo, d)
            if cand < today:
                cand = date(today.year + 1, mo, d)
            return cand.isoformat()
        except ValueError:
            return None
    if "모레" in text:
        return (today + timedelta(days=2)).isoformat()
    if "내일" in text:
        return (today + timedelta(days=1)).isoformat()
    if "오늘" in text:
        return today.isoformat()
    m = re.search(r"(다음\s*주|담\s*주|이번\s*주)?\s*([월화수목금토일])요일", text)
    if m:
        target = WD.index(m[2])
        base = today
        if m[1] and ("다음" in m[1] or "담" in m[1]):
            base = today + timedelta(days=7 - today.weekday())  # 다음 주 월요일
            return (base + timedelta(days=target)).isoformat()
        if m[1]:  # 이번 주
            return (today - timedelta(days=today.weekday()) + timedelta(days=target)).isoformat()
        return (today + timedelta(days=(target - today.weekday()) % 7 or 7)).isoformat()
    if re.search(r"(다음|담)\s*주", text):
        return (today + timedelta(days=7)).isoformat()
    return None


_TIME = re.compile(r"(?:(오전|오후|저녁|밤|새벽)\s*)?(\d{1,2})\s*(?::\s*(\d{2})|시\s*(?:(\d{1,2})\s*분|(반))?)")


def find_times(text: str) -> list[tuple[str, int, int]]:
    """(HH:MM, 시작 위치, 끝 위치) 목록. '17:30', '오후 5시 반', '5시 30분'."""
    out = []
    for m in _TIME.finditer(text):
        ap, h = m[1], int(m[2])
        mm = int(m[3]) if m[3] else (int(m[4]) if m[4] else (30 if m[5] else 0))
        if not (m[3] or "시" in m[0]):
            continue
        if ap in ("오후", "저녁", "밤") and h < 12:
            h += 12
        if ap == "새벽" and h == 12:
            h = 0
        if not ap and h <= 8 and ("시" in m[0]) and not m[3]:
            h += 12  # '5시 반' 같은 낮 표현은 오후로 해석 (공연·카페 맥락)
        if h > 24 or mm > 59:
            continue
        out.append((_hm(h % 24, mm), m.start(), m.end()))
    return out


def parse_times(text: str) -> dict:
    res: dict = {"start_time": None, "entry_time": None}
    for t, s, e in find_times(text):
        after, before = text[e:e + 8], text[max(0, s - 8):s]
        if re.match(r"\s*(부터|이후|에\s*출발|출발)", after) or "출발" in before[-4:]:
            res["start_time"] = res["start_time"] or t
        elif re.match(r"\s*(입장|까지|전에|마감|전)", after) or "입장" in before[-5:] or "마감" in before[-5:]:
            res["entry_time"] = res["entry_time"] or t
    return res


def parse_margin(text: str) -> int | None:
    m = re.search(r"여유\s*(?:시간)?\s*(\d{1,3})\s*분", text)
    return int(m[1]) if m else None


def parse_wait(text: str) -> int | None:
    m = re.search(r"(?:대기|웨이팅|줄)\D{0,6}(\d{1,3})\s*분", text) or re.search(r"(\d{1,3})\s*분\s*(?:대기|웨이팅|기다)", text)
    return int(m[1]) if m else None


def parse_pins(text: str) -> list[str]:
    pins = []
    for m in re.finditer(r"([가-힣A-Za-z]{2,8}?)\s*(?:은|는|만|을|를|이|가)?\s*꼭", text):
        w = m[1]
        for k in _KW:
            if k in w:
                pins.append(k)
    return list(dict.fromkeys(pins))


def parse_drop(text: str) -> int | None:
    nums = {"한": 1, "하나": 1, "1": 1, "두": 2, "둘": 2, "2": 2, "세": 3, "셋": 3, "3": 3}
    m = re.search(r"(한|두|세|\d)\s*(?:곳|군데|개|개소)\s*(?:만\s*)?(?:줄|빼|덜|제외)", text) or \
        re.search(r"(하나|둘|셋)\s*(?:만\s*)?(?:줄|빼|덜|제외)", text)
    return nums.get(m[1]) if m else None


def kind_for_keyword(word: str) -> str | None:
    for k, v in _KW.items():
        if k in word:
            return v
    return None


def classify_intent(text: str, has_plan: bool, has_proposal: bool) -> tuple[str, str]:
    """(intent, 이유). 규칙 기반 분류."""
    t = text.replace(" ", "")
    if re.search(r"캘린더|달력|일정에\s*(등록|추가)", text):
        return "register_calendar", "캘린더 등록 표현"
    if re.search(r"(확정|저장|이걸로|이대로).{0,6}(해|할게|할래|하자)?", text) and has_proposal and \
            not re.search(r"줄여|빼|바꿔", text):
        return "confirm_plan", "직전 제안을 확정하겠다는 표현"
    if re.search(r"대기|웨이팅|소진|품절|다\s*떨어|매진|늦었|늦을", text):
        return "live_replan", "현장 상황 변화 제보"
    # 길찾기·주변·여행 (공연 전 동선 계산보다 먼저 본다)
    if re.search(r"근처|주변|가까운", text) and parse_category(text):
        return "nearby", "장소 근처의 카페·맛집 등을 찾는 요청"
    if parse_category(text) in ("cafe", "food", "culture") and re.search(r"추천|알려|어디|찾아|있어|뭐\s*있", text)             and parse_anchor(text) and not re.search(r"공연\s*전|입장", text):
        return "nearby", "지역의 카페·맛집 등을 찾는 요청"
    if re.search(r"어떻게\s*가|가는\s*(길|법|방법)|가려면|대중교통|지하철|버스|전철|몇\s*분\s*걸|얼마나\s*걸|"
                 r"이동\s*(시간|경로|방법|동선)|동선\s*(알려|어때)|길\s*(찾|알려)|환승|교통", text):
        return "route_guide", "장소 사이 이동 방법·시간을 묻는 요청"
    if re.search(r"여행|당일치기|반나절|하루\s*(코스|일정)|놀\s*(곳|코스|만한)|놀거리|볼거리|할거리|갈\s*만한|가볼\s*만한|데이트|(코스|동선|일정)\s*(추천|짜)|어디\s*(가|갈|놀)", text)             and not re.search(r"공연\s*전|입장", text) and parse_area(text):
        return "trip_suggest", "지역 이름으로 하루 코스를 제안해 달라는 요청"
    if re.search(r"찍어도|촬영|영상|삼각대|방명록.*(써|돼)|운영\s*시간|몇\s*시까지\s*열|특전.*(뭐|언제|몇)|돼\??$|되나요|되나\?", text):
        return "notice_qa", "행사·장소 규칙을 묻는 질문"
    if re.search(r"다음\s*주|담\s*주|다음에도|또\s*할\s*수|기간|언제까지", text) and "할 수" in text or \
            re.search(r"다음\s*주에도|다음\s*주\s*에\s*도", text):
        return "check_next_week", "다른 날짜에도 가능한지 묻는 질문"
    if re.search(r"줄여|빼\s*줘|덜어|제외|꼭\s*가", text) and (has_proposal or has_plan or "꼭" in text):
        return "adjust_course", "고정 미션을 두고 선택 미션을 줄이는 요청"
    if re.search(r"어디까지|몇\s*곳|갈\s*수\s*있|공연\s*전|입장|코스\s*짜|짜\s*줘|다\s*돌", text):
        return "plan_before_show", "공연 전 가능한 미션을 묻는 요청"
    if t in ("안녕", "안녕하세요", "도움말", "뭐해") or re.search(r"안녕|고마워|사용법|도와|뭐\s*할\s*수", text):
        return "smalltalk", "인사·사용법 질문"
    return "smalltalk", "분류할 Tool 요청이 없음"


def analyze_rules(text: str, today: date, has_plan: bool, has_proposal: bool, artists: list[str]) -> dict:
    intent, reason = classify_intent(text, has_plan, has_proposal)
    times = parse_times(text)
    cond = {
        "visit_date": parse_date(text, today),
        "start_time": times["start_time"], "entry_time": times["entry_time"],
        "margin_min": parse_margin(text), "wait_min": parse_wait(text),
        "pin_keywords": parse_pins(text) or None, "drop_count": parse_drop(text),
        "concert_query": next((a for a in artists if a and a in text), None),
        "sold_out": bool(re.search(r"소진|품절|매진|다\s*떨어", text)) or None,
    }
    if intent in TRAVEL_INTENTS:
        origin, dest = parse_route_places(text)
        cond.update({"origin": origin, "destination": dest, "anchor": parse_anchor(text),
                     "category": parse_category(text), "area": parse_area(text), "transport": parse_transport(text)})
    # '3시 이후' 같은 표현: 단독 시각이 '이후' 뒤에 오면 시작 시각
    if not cond["start_time"]:
        m = re.search(r"(오전|오후)?\s*\d{1,2}\s*시(?:\s*\d{1,2}\s*분|\s*반)?\s*이후", text)
        if m:
            ft = find_times(m[0])
            cond["start_time"] = ft[0][0] if ft else None
    return {"intent": intent, "reason": reason, "conditions": {k: v for k, v in cond.items() if v not in (None, [])}}
