# 검증 결과 — 대표 시나리오 (4.7)

- 생성: `pnpm verify:api` · 2026-11-20 16:37 · 기준일 2026-11-18 · 코스 `course-saengka-3`
- 환경: 키 상태 {"llm": false, "kopis": false, "kakao": false, "tmap": false} · 기본 데이터 모드 True · 재계획 상한 3
- 답변 방식: 사용자 화면 **깊게 탐색하기**(`mode=pw`, Planner·Worker + 로깅 Agent 검증) 기준으로 기록하고, **일반 채팅**(`mode=basic`) 처리 시간을 함께 적었다.

## 1. 요약

| # | 경우 | 기대한 동작 | 실제 판단 | 재계획 | Tool 호출 | 처리 시간(깊게/일반) | 로깅 판정 | 결과 |
|---|---|---|---|---|---|---|---|---|
| S1 | 제약을 한 번에 충족 | 재계획 없이 4곳 가능, 출발 한계·판단 근거·확정 제안을 함께 제시 | ok | 0 | 10 | 251ms / 178ms | ok | 일치 |
| S2 | 재계획이 필요한 요청 | 시간이 모자라 미션을 줄여 다시 짜고(재계획 1~3회), 이미 확보한 결과는 다시 부르지 않음 | ok | 1 | 11 | 147ms / 154ms | ok | 일치 |
| S3 | 재계획 상한에 도달 | 상한(3회)에서 멈추고 사유와 조건 조정 질문, 로깅 Agent 가 과다 재계획(EXCESSIVE_REPLAN)으로 판정 | limit | 3 | 13 | 196ms / 175ms | anomaly | 일치 |
| S4 | Tool 하나가 실패 | 외부 API 키 없음(KEY_MISSING) → 서비스는 멈추지 않고 판단 보류 + 설정 안내, 재계획하지 않음 | hold | 0 | 9 | 402ms / 148ms | ok | 일치 |
| S5 | Tool 이 필요 없는 요청 | 의도 smalltalk, Tool 호출 0회 | smalltalk | 0 | 0 | 106ms / 86ms | ok | 일치 |
| S6 | 조건이 모자라 되묻기 | 날짜·입장·출발 시각이 없어 Tool 을 부르기 전에 되물음 | plan_before_show | 0 | 0 | 98ms / 105ms | undeterminable | 일치 |
| S7 | 후속 요청(조건 하나만 변경) | 입장 시각만 17:00 으로 바뀌고 날짜·출발 시각은 유지 | ok | 0 | 10 | 120ms / 145ms | ok | 일치 |
| S8 | 공지 근거 질문 | 주최 공지 문장을 근거로 답하고 근거 공지(출처·날짜)를 함께 제시 | conflict | 0 | 1 | 121ms / 119ms | ok | 일치 |

- 처리 시간(NF3005): 대표 요청은 모두 위 표의 시간 안에 끝난다. 실제 외부 API·LLM 을 켜면 호출 대기만큼 늘어난다.
- 로깅 판정 `undeterminable`(판정 불가)은 Tool 을 부르기 전에 되물어 계획 이벤트가 없는 실행에 붙는다. 근거 이벤트가 없으면 '이상 없음'이 아니라 '판정 불가'로 남기라는 F3020 요구대로의 결과다.
- 키가 없는 환경에서는 S3 의 원인 진단(LLM)을 건너뛰고 그 사실을 남긴다. 판정과 실행 로그는 그대로 남는다.

## 2. 요청별 기록

### S1. 제약을 한 번에 충족

- **요청**: 토요일 12시부터 가능해. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장
- **실행 단계**: analyze → plan → execute → judge → respond
- **Tool 호출 이력**: kopis_get_performance_detail, kakao_search_places, kakao_search_places, kakao_search_places, kakao_search_places, calendar_list_events, tmap_walk_route, tmap_walk_route, tmap_walk_route, tmap_walk_route
- **재계획**: 0회
- **로깅 Agent 판정**: ok (경고: 없음)
- **기대한 동작**: 재계획 없이 4곳 가능, 출발 한계·판단 근거·확정 제안을 함께 제시
- **실제와 차이**: 없음 (기대와 일치)
- **최종 응답**:

> 리센느 팬콘서트 입장 17:30 기준으로 4곳을 돌 수 있어요. 마지막 곳은 17:14까지 나오면 돼요 (입장 17:30 − 도보 6분 − 여유 10분 = 17:14). 대기 시간은 알 수 없어서 '17:14까지 나올 수 있을 때' 가능해요. 이동 시간은 직선거리로 계산한 예상 시간이라 실제와 조금 다를 수 있어요.

### S2. 재계획이 필요한 요청

- **요청**: 토요일 15시 20분부터 움직일 수 있어. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장
- **실행 단계**: analyze → plan → execute → judge → replan → execute → judge → respond
- **Tool 호출 이력**: kopis_get_performance_detail, kakao_search_places, kakao_search_places, kakao_search_places, kakao_search_places, calendar_list_events, tmap_walk_route, tmap_walk_route, tmap_walk_route, tmap_walk_route, tmap_walk_route
- **재계획**: 1회 — 입장 17:30 − 도보 6분 − 여유 10분 = 17:14 보다 18분 모자라 '카페 두두 · 특전 인증'을(를) 뺐어요
- **로깅 Agent 판정**: ok (경고: 없음)
- **기대한 동작**: 시간이 모자라 미션을 줄여 다시 짜고(재계획 1~3회), 이미 확보한 결과는 다시 부르지 않음
- **실제와 차이**: 없음 (기대와 일치)
- **최종 응답**:

> 처음 코스는 시간이 모자라 1번 다시 짜서 3곳으로 줄였어요. 마지막 곳은 17:06까지 나오면 돼요 (입장 17:30 − 도보 14분 − 여유 10분 = 17:06). 대기 시간은 알 수 없어서 '17:06까지 나올 수 있을 때' 가능해요. 빠진 곳: 카페 두두 · 특전 인증 (원본 코스에 남아 있고 도감에 보관할 수 있어요). 이동 시간은 직선거리로 계산한 예상 시간이라 실제와 조금 다를 수 있어요.

### S3. 재계획 상한에 도달

- **요청**: 토요일 16시 50분부터 움직여. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장
- **실행 단계**: analyze → plan → execute → judge → replan → execute → judge → replan → execute → judge → replan → execute → judge → respond
- **Tool 호출 이력**: kopis_get_performance_detail, kakao_search_places, kakao_search_places, kakao_search_places, kakao_search_places, calendar_list_events, tmap_walk_route, tmap_walk_route, tmap_walk_route, tmap_walk_route, tmap_walk_route, tmap_walk_route, tmap_walk_route
- **재계획**: 3회 — 입장 17:30 − 도보 6분 − 여유 10분 = 17:14 보다 108분 모자라 '카페 두두 · 특전 인증'을(를) 뺐어요; 입장 17:30 − 도보 14분 − 여유 10분 = 17:06 보다 78분 모자라 '카페 라라 · 포토존 한 장'을(를) 뺐어요; 입장 17:30 − 도보 14분 − 여유 10분 = 17:06 보다 53분 모자라 '책방 하나 · 방명록 한 줄'을(를) 뺐어요
- **로깅 Agent 판정**: anomaly (경고: EXCESSIVE_REPLAN) · 진단: LLM 키가 없어 진단을 건너뜀
- **기대한 동작**: 상한(3회)에서 멈추고 사유와 조건 조정 질문, 로깅 Agent 가 과다 재계획(EXCESSIVE_REPLAN)으로 판정
- **실제와 차이**: 없음 (기대와 일치)
- **최종 응답**:

> 코스를 최대 횟수(3번)까지 다시 짜 봤지만 입장 17:30 − 도보 31분 − 여유 10분 = 16:49 안에 들어오지 못해요. 마지막 미션을 마치는 시각 17:20가 늦어도 나와야 할 시각 16:49를 31분 넘겨요. 입장 시각이나 출발 시각, 고정 미션을 조정해 볼까요? 이동 시간은 직선거리로 계산한 예상 시간이라 실제와 조금 다를 수 있어요.

### S4. Tool 하나가 실패

- **요청**: 토요일 12시부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장
- **실행 단계**: analyze → plan → execute → judge → respond
- **Tool 호출 이력**: kopis_get_performance_detail ✗KEY_MISSING, kakao_search_places ✗KEY_MISSING, kakao_search_places ✗KEY_MISSING, kakao_search_places ✗KEY_MISSING, kakao_search_places ✗KEY_MISSING, calendar_list_events, tmap_walk_route ✗KEY_MISSING, tmap_walk_route ✗KEY_MISSING, tmap_walk_route ✗KEY_MISSING
- **재계획**: 0회
- **로깅 Agent 판정**: ok (경고: 없음)
- **기대한 동작**: 외부 API 키 없음(KEY_MISSING) → 서비스는 멈추지 않고 판단 보류 + 설정 안내, 재계획하지 않음
- **실제와 차이**: 없음 (기대와 일치)
- **최종 응답**:

> 이동 시간을 확인하지 못해서 도착 가능 여부는 판단하지 않았어요. (확인 못한 구간: 카페 모모 · 컵홀더 받기 → 카페 라라 · 포토존 한 장; 카페 라라 · 포토존 한 장 → 책방 하나 · 방명록 한 줄; 책방 하나 · 방명록 한 줄 → 카페 두두 · 특전 인증)

### S5. Tool 이 필요 없는 요청

- **요청**: 안녕! 뭐 할 수 있어?
- **실행 단계**: analyze → respond
- **Tool 호출 이력**: 없음
- **재계획**: 0회
- **로깅 Agent 판정**: ok (경고: 없음)
- **기대한 동작**: 의도 smalltalk, Tool 호출 0회
- **실제와 차이**: 없음 (기대와 일치)
- **최종 응답**:

> 안녕하세요, 토마예요! 이런 걸 도와드릴 수 있어요.
> • 공연 전에 어디까지 갈 수 있어?
> • 포토존은 꼭 가고 한 곳만 줄여 줘
> • 이 코스 다음 주에도 할 수 있어?
> • 포토존에서 영상도 찍어도 돼?
> • 대기가 30분이래
> • 성수 하루 코스 짜줘
> • 해운대 맛집 알려줘
> • 홍대입구역에서 롤링홀까지 어떻게 가?

### S6. 조건이 모자라 되묻기

- **요청**: 공연 전에 어디까지 갈 수 있어? 리센느
- **실행 단계**: analyze → respond
- **Tool 호출 이력**: 없음
- **재계획**: 0회
- **로깅 Agent 판정**: undeterminable (경고: NO_PLAN_EVENT)
- **기대한 동작**: 날짜·입장·출발 시각이 없어 Tool 을 부르기 전에 되물음
- **실제와 차이**: 없음 (기대와 일치)
- **최종 응답**:

> 방문일이 언제예요? (예: 이번 토요일, 11월 22일) / 공연 입장 마감은 몇 시예요? (예: 17:30 입장) / 몇 시부터 움직일 수 있어요? (예: 12시부터)

### S7. 후속 요청(조건 하나만 변경)

- **요청**: 입장은 17:00으로 바꿔줘. 공연 전에 어디까지 갈 수 있어?
- **실행 단계**: analyze → plan → execute → judge → respond
- **Tool 호출 이력**: kopis_get_performance_detail, kakao_search_places, kakao_search_places, kakao_search_places, kakao_search_places, calendar_list_events, tmap_walk_route, tmap_walk_route, tmap_walk_route, tmap_walk_route
- **재계획**: 0회
- **로깅 Agent 판정**: ok (경고: 없음)
- **기대한 동작**: 입장 시각만 17:00 으로 바뀌고 날짜·출발 시각은 유지
- **실제와 차이**: 없음 (기대와 일치)
- **최종 응답**:

> 리센느 팬콘서트 입장 17:00 기준으로 4곳을 돌 수 있어요. 마지막 곳은 16:44까지 나오면 돼요 (입장 17:00 − 도보 6분 − 여유 10분 = 16:44). 대기 시간은 알 수 없어서 '16:44까지 나올 수 있을 때' 가능해요. 이동 시간은 직선거리로 계산한 예상 시간이라 실제와 조금 다를 수 있어요.

### S8. 공지 근거 질문

- **요청**: 포토존에서 영상도 찍어도 돼?
- **실행 단계**: analyze → plan → execute → judge → respond
- **Tool 호출 이력**: notice_search
- **재계획**: 0회
- **로깅 Agent 판정**: ok (경고: 없음)
- **기대한 동작**: 주최 공지 문장을 근거로 답하고 근거 공지(출처·날짜)를 함께 제시
- **실제와 차이**: 없음 (기대와 일치)
- **최종 응답**:

> 공지가 서로 달라서 '확인 필요'예요. 가장 최근 공지(2026-11-16)를 먼저 보되 현장 안내를 꼭 확인해 주세요.
> • 11월 16일부터 포토존 영상 촬영은 15초 이내에 한하여 허용합니다. (주최 공지 업데이트 · 카페 라라, 2026-11-16)
> • 포토존에서는 사진 촬영이 가능합니다. (주최 공지 · 카페 라라 안내, 2026-11-12)
> • 다른 방문객 보호를 위해 영상 촬영은 불가하며 삼각대 사용도 제한됩니다. (주최 공지 · 카페 라라 안내, 2026-11-12)

## 3. 실행 로그 샘플

### 대표 요청 1건의 전체 실행 로그 (S1, 한 번에 충족)

`session_id=verify-S1-pw` · `run_id=run-d4de1703a4` · 이벤트 36개 (발생 순서)

| seq | 이벤트 | 내용 |
|---|---|---|
| 1 | `run_start` | {"message": "토요일 12시부터 가능해. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", "mode": "pw", "worker_llm": false, "context": {"course_id": "course-saengka-3"}} |
| 2 | `step_start` | {"step": "analyze"} |
| 3 | `llm_decision` | {"decision": "intent", "value": "plan_before_show", "reason": "공연 전 가능한 미션을 묻는 요청", "source": "rule"} |
| 4 | `step_end` | {"step": "analyze", "intent": "plan_before_show", "conditions": {"visit_date": "2026-11-21", "start_time": "12:00", "entry_time": "17:30", "concert_query": "리센느", "margin_min": 10}, "changed": {"visit_date": "2026-11-… |
| 5 | `step_start` | {"step": "plan"} |
| 6 | `plan_created` | {"steps": ["kopis_get_performance_detail", "kakao_search_places", "calendar_list_events", "tmap_walk_route"], "source": "rule", "reason": "의도별 기본 계획 사용", "fixed": {"visit_date": "2026-11-21", "start_time": "12:00", "e… |
| 7 | `agent_message` | {"sender": "planner", "to": "worker", "kind": "task_list", "steps": ["kopis_get_performance_detail", "kakao_search_places", "calendar_list_events", "tmap_walk_route"]} |
| 8 | `step_end` | {"step": "plan", "steps": ["kopis_get_performance_detail", "kakao_search_places", "calendar_list_events", "tmap_walk_route"], "active": ["m1", "m2", "m3", "m4"], "pinned": []} |
| 9 | `step_start` | {"step": "execute", "replans": 0} |
| 10 | `tool_request` | {"task_id": "t1", "tool": "kopis_get_performance_detail", "args": {"performance_id": "PF-DEMO-001", "date": "2026-11-21"}, "attempt": 1, "planned": true} |
| 11 | `tool_result` | {"task_id": "t1", "tool": "kopis_get_performance_detail", "ok": true, "cached": false, "summary": "회차 3개", "elapsed_ms": 8, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 12 | `tool_request` | {"task_id": "t2", "tool": "kakao_search_places", "args": {"query": "카페 모모", "lat": 37.51, "lng": 127.11}, "attempt": 1, "planned": true} |
| 13 | `tool_result` | {"task_id": "t2", "tool": "kakao_search_places", "ok": true, "cached": false, "summary": "places 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 14 | `tool_request` | {"task_id": "t3", "tool": "kakao_search_places", "args": {"query": "카페 라라", "lat": 37.514, "lng": 127.115}, "attempt": 1, "planned": true} |
| 15 | `tool_result` | {"task_id": "t3", "tool": "kakao_search_places", "ok": true, "cached": false, "summary": "places 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 16 | `tool_request` | {"task_id": "t4", "tool": "kakao_search_places", "args": {"query": "책방 하나", "lat": 37.517, "lng": 127.119}, "attempt": 1, "planned": true} |
| 17 | `tool_result` | {"task_id": "t4", "tool": "kakao_search_places", "ok": true, "cached": false, "summary": "places 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 18 | `tool_request` | {"task_id": "t5", "tool": "kakao_search_places", "args": {"query": "카페 두두", "lat": 37.5195, "lng": 127.1235}, "attempt": 1, "planned": true} |
| 19 | `tool_result` | {"task_id": "t5", "tool": "kakao_search_places", "ok": true, "cached": false, "summary": "places 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 20 | `tool_request` | {"task_id": "t6", "tool": "calendar_list_events", "args": {"date": "2026-11-21"}, "attempt": 1, "planned": true} |
| 21 | `tool_result` | {"task_id": "t6", "tool": "calendar_list_events", "ok": true, "cached": false, "summary": "events 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": null, "expected": null} |
| 22 | `tool_request` | {"task_id": "t7", "tool": "tmap_walk_route", "args": {"from_lat": 37.51, "from_lng": 127.11, "to_lat": 37.514, "to_lng": 127.115}, "attempt": 1, "planned": true} |
| 23 | `tool_result` | {"task_id": "t7", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 11분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 24 | `tool_request` | {"task_id": "t8", "tool": "tmap_walk_route", "args": {"from_lat": 37.514, "from_lng": 127.115, "to_lat": 37.517, "to_lng": 127.119}, "attempt": 1, "planned": true} |
| 25 | `tool_result` | {"task_id": "t8", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 8분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 26 | `tool_request` | {"task_id": "t9", "tool": "tmap_walk_route", "args": {"from_lat": 37.517, "from_lng": 127.119, "to_lat": 37.5195, "to_lng": 127.1235}, "attempt": 1, "planned": true} |
| 27 | `tool_result` | {"task_id": "t9", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 8분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 28 | `tool_request` | {"task_id": "t10", "tool": "tmap_walk_route", "args": {"from_lat": 37.5195, "from_lng": 127.1235, "to_lat": 37.5205, "to_lng": 127.127}, "attempt": 1, "planned": true} |
| 29 | `tool_result` | {"task_id": "t10", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 6분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 30 | `step_end` | {"step": "execute", "tool_calls": 10, "cache_hits": 0, "reused_results": 0} |
| 31 | `step_start` | {"step": "judge"} |
| 32 | `agent_message` | {"sender": "logging_agent", "to": "planner", "kind": "verification", "status": "ok", "findings": []} |
| 33 | `step_end` | {"step": "judge", "status": "ok", "slack": 182, "formula": "입장 17:30 − 도보 6분 − 여유 10분 = 17:14"} |
| 34 | `step_start` | {"step": "respond"} |
| 35 | `step_end` | {"step": "respond", "reply_len": 177} |
| 36 | `run_end` | {"elapsed_ms": 251, "intent": "plan_before_show", "replans": 0} |

### 재계획이 발생한 사례의 전체 실행 로그 (S2)

`session_id=verify-S2-pw` · `run_id=run-dcc7384723` · 이벤트 46개 (발생 순서)

| seq | 이벤트 | 내용 |
|---|---|---|
| 1 | `run_start` | {"message": "토요일 15시 20분부터 움직일 수 있어. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", "mode": "pw", "worker_llm": false, "context": {"course_id": "course-saengka-3"}} |
| 2 | `step_start` | {"step": "analyze"} |
| 3 | `llm_decision` | {"decision": "intent", "value": "plan_before_show", "reason": "공연 전 가능한 미션을 묻는 요청", "source": "rule"} |
| 4 | `step_end` | {"step": "analyze", "intent": "plan_before_show", "conditions": {"visit_date": "2026-11-21", "start_time": "15:20", "entry_time": "17:30", "concert_query": "리센느", "margin_min": 10}, "changed": {"visit_date": "2026-11-… |
| 5 | `step_start` | {"step": "plan"} |
| 6 | `plan_created` | {"steps": ["kopis_get_performance_detail", "kakao_search_places", "calendar_list_events", "tmap_walk_route"], "source": "rule", "reason": "의도별 기본 계획 사용", "fixed": {"visit_date": "2026-11-21", "start_time": "15:20", "e… |
| 7 | `agent_message` | {"sender": "planner", "to": "worker", "kind": "task_list", "steps": ["kopis_get_performance_detail", "kakao_search_places", "calendar_list_events", "tmap_walk_route"]} |
| 8 | `step_end` | {"step": "plan", "steps": ["kopis_get_performance_detail", "kakao_search_places", "calendar_list_events", "tmap_walk_route"], "active": ["m1", "m2", "m3", "m4"], "pinned": []} |
| 9 | `step_start` | {"step": "execute", "replans": 0} |
| 10 | `tool_request` | {"task_id": "t1", "tool": "kopis_get_performance_detail", "args": {"performance_id": "PF-DEMO-001", "date": "2026-11-21"}, "attempt": 1, "planned": true} |
| 11 | `tool_result` | {"task_id": "t1", "tool": "kopis_get_performance_detail", "ok": true, "cached": false, "summary": "회차 3개", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 12 | `tool_request` | {"task_id": "t2", "tool": "kakao_search_places", "args": {"query": "카페 모모", "lat": 37.51, "lng": 127.11}, "attempt": 1, "planned": true} |
| 13 | `tool_result` | {"task_id": "t2", "tool": "kakao_search_places", "ok": true, "cached": false, "summary": "places 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 14 | `tool_request` | {"task_id": "t3", "tool": "kakao_search_places", "args": {"query": "카페 라라", "lat": 37.514, "lng": 127.115}, "attempt": 1, "planned": true} |
| 15 | `tool_result` | {"task_id": "t3", "tool": "kakao_search_places", "ok": true, "cached": false, "summary": "places 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 16 | `tool_request` | {"task_id": "t4", "tool": "kakao_search_places", "args": {"query": "책방 하나", "lat": 37.517, "lng": 127.119}, "attempt": 1, "planned": true} |
| 17 | `tool_result` | {"task_id": "t4", "tool": "kakao_search_places", "ok": true, "cached": false, "summary": "places 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 18 | `tool_request` | {"task_id": "t5", "tool": "kakao_search_places", "args": {"query": "카페 두두", "lat": 37.5195, "lng": 127.1235}, "attempt": 1, "planned": true} |
| 19 | `tool_result` | {"task_id": "t5", "tool": "kakao_search_places", "ok": true, "cached": false, "summary": "places 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 20 | `tool_request` | {"task_id": "t6", "tool": "calendar_list_events", "args": {"date": "2026-11-21"}, "attempt": 1, "planned": true} |
| 21 | `tool_result` | {"task_id": "t6", "tool": "calendar_list_events", "ok": true, "cached": false, "summary": "events 1건", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": null, "expected": null} |
| 22 | `tool_request` | {"task_id": "t7", "tool": "tmap_walk_route", "args": {"from_lat": 37.51, "from_lng": 127.11, "to_lat": 37.514, "to_lng": 127.115}, "attempt": 1, "planned": true} |
| 23 | `tool_result` | {"task_id": "t7", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 11분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 24 | `tool_request` | {"task_id": "t8", "tool": "tmap_walk_route", "args": {"from_lat": 37.514, "from_lng": 127.115, "to_lat": 37.517, "to_lng": 127.119}, "attempt": 1, "planned": true} |
| 25 | `tool_result` | {"task_id": "t8", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 8분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 26 | `tool_request` | {"task_id": "t9", "tool": "tmap_walk_route", "args": {"from_lat": 37.517, "from_lng": 127.119, "to_lat": 37.5195, "to_lng": 127.1235}, "attempt": 1, "planned": true} |
| 27 | `tool_result` | {"task_id": "t9", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 8분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 28 | `tool_request` | {"task_id": "t10", "tool": "tmap_walk_route", "args": {"from_lat": 37.5195, "from_lng": 127.1235, "to_lat": 37.5205, "to_lng": 127.127}, "attempt": 1, "planned": true} |
| 29 | `tool_result` | {"task_id": "t10", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 6분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 30 | `step_end` | {"step": "execute", "tool_calls": 10, "cache_hits": 0, "reused_results": 0} |
| 31 | `step_start` | {"step": "judge"} |
| 32 | `agent_message` | {"sender": "logging_agent", "to": "planner", "kind": "verification", "status": "ok", "findings": []} |
| 33 | `step_end` | {"step": "judge", "status": "infeasible", "slack": -18, "formula": "입장 17:30 − 도보 6분 − 여유 10분 = 17:14"} |
| 34 | `step_start` | {"step": "replan", "n": 1} |
| 35 | `replan` | {"n": 1, "kind": "infeasible", "dropped": ["m4"], "reason": "입장 17:30 − 도보 6분 − 여유 10분 = 17:14 보다 18분 모자라 '카페 두두 · 특전 인증'을(를) 뺐어요"} |
| 36 | `agent_message` | {"sender": "planner", "to": "worker", "kind": "replan", "dropped": "m4", "n": 1} |
| 37 | `step_end` | {"step": "replan", "n": 1, "note": "이미 확보한 장소·도보 결과는 다시 조회하지 않아요"} |
| 38 | `step_start` | {"step": "execute", "replans": 1} |
| 39 | `tool_request` | {"task_id": "t11", "tool": "tmap_walk_route", "args": {"from_lat": 37.517, "from_lng": 127.119, "to_lat": 37.5205, "to_lng": 127.127}, "attempt": 1, "planned": true} |
| 40 | `tool_result` | {"task_id": "t11", "tool": "tmap_walk_route", "ok": true, "cached": false, "summary": "도보 14분 (estimate)", "elapsed_ms": 0, "attempt": 1, "error": null, "demo": true, "expected": null} |
| 41 | `step_end` | {"step": "execute", "tool_calls": 11, "cache_hits": 0, "reused_results": 5} |
| 42 | `step_start` | {"step": "judge"} |
| 43 | `step_end` | {"step": "judge", "status": "ok", "slack": 12, "formula": "입장 17:30 − 도보 14분 − 여유 10분 = 17:06"} |
| 44 | `step_start` | {"step": "respond"} |
| 45 | `step_end` | {"step": "respond", "reply_len": 227} |
| 46 | `run_end` | {"elapsed_ms": 147, "intent": "plan_before_show", "replans": 1} |

## 4. 구조 변경 전후 비교 (F3021)

일반 채팅 = 단일 흐름(`basic`), 깊게 탐색하기 = Planner·Worker(`pw`). Worker 의 LLM 판단을 끈 경우와 켠 경우를 함께 잰다.

| 요청 | 구성 | 판단 | 재계획 | Tool | LLM | 시간(ms) | 로깅 판정 |
|---|---|---|---|---|---|---|---|
| 제약을 한 번에 충족 | 단일 흐름 (일반 채팅) | ok | 0 | 10 | 0 | 158 | ok |
| 제약을 한 번에 충족 | P·W, Worker LLM 끔 | ok | 0 | 10 | 0 | 183 | ok |
| 제약을 한 번에 충족 | P·W, Worker LLM 켬 (깊게 탐색하기) | ok | 0 | 10 | 0 | 204 | ok |
| 재계획이 필요한 요청 | 단일 흐름 (일반 채팅) | ok | 1 | 11 | 0 | 149 | ok |
| 재계획이 필요한 요청 | P·W, Worker LLM 끔 | ok | 1 | 11 | 0 | 176 | ok |
| 재계획이 필요한 요청 | P·W, Worker LLM 켬 (깊게 탐색하기) | ok | 1 | 11 | 0 | 142 | ok |
| 재계획 상한에 도달 | 단일 흐름 (일반 채팅) | limit | 3 | 13 | 0 | 189 | anomaly |
| 재계획 상한에 도달 | P·W, Worker LLM 끔 | limit | 3 | 13 | 0 | 137 | anomaly |
| 재계획 상한에 도달 | P·W, Worker LLM 켬 (깊게 탐색하기) | limit | 3 | 13 | 0 | 143 | anomaly |
| Tool 하나가 실패 | 단일 흐름 (일반 채팅) | hold | 0 | 9 | 0 | 164 | ok |
| Tool 하나가 실패 | P·W, Worker LLM 끔 | hold | 0 | 9 | 0 | 151 | ok |
| Tool 하나가 실패 | P·W, Worker LLM 켬 (깊게 탐색하기) | hold | 0 | 9 | 0 | 162 | ok |
| Tool 이 필요 없는 요청 | 단일 흐름 (일반 채팅) | smalltalk | 0 | 0 | 0 | 115 | ok |
| Tool 이 필요 없는 요청 | P·W, Worker LLM 끔 | smalltalk | 0 | 0 | 0 | 117 | ok |
| Tool 이 필요 없는 요청 | P·W, Worker LLM 켬 (깊게 탐색하기) | smalltalk | 0 | 0 | 0 | 107 | ok |

> LLM 키가 없는 환경이라 LLM 호출 수가 모두 0 이다. 키를 넣고 `pnpm verify:api` 를 다시 돌리면 분석·계획·Worker 판단 호출이 집계된다. Worker 가 재시도할 수 있는 실패에서만 LLM 을 부르는지는 가짜 LLM 으로 `test_worker_llm_only_for_retryable_failures` · `test_worker_llm_off_never_calls_llm` 에서 확인한다.

## 5. 초기 구현에서 발견한 차이와 수정

| 발견한 차이 | 원인 | 수정 |
|---|---|---|
| '가능해'가 들어간 동선 질문이 공지 질문으로 분류됨 | 공지 의도 규칙이 '가능'만 보고 판단 | 분류 규칙에 동선 키워드 우선순위 추가 |
| 공지 검색이 '영상 촬영 불가' 문장을 놓쳐 충돌을 감지 못함 | 의미 유사도만으로 순위를 매김 | 주제어(영상·촬영) 가산점 |
| 응답의 로깅 판정 `verdict` 와 공지 판정이 같은 키를 씀 | 응답 필드 이름 충돌 | 공지 판정을 `notice_verdict` 로 분리 |
| 가까운 구간의 대중교통 '결과 없음'을 Worker 가 재시도 | 예상된 실패와 고칠 수 있는 실패를 구분하지 않음 | `meta.final` 이면 재시도 생략, 조건부 Tool 은 계획 불일치로 보지 않음 |
| temperature 를 지원하지 않는 모델에서 모든 LLM 호출이 조용히 실패 | 모델별 파라미터 차이 | 거부 응답이면 temperature 를 빼고 다시 요청 |
