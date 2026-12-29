---
name: boundary-agent
description: agent-api(FastAPI) 코스 조회 경계 — HTTP 클라이언트 · 타임아웃 · Resilience4j 서킷브레이커 · Caffeine 캐시 · stale 대체 · 내부 토큰 · 요청 ID 전파를 담당. 서버 간 호출이나 장애 대응을 바꿀 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# boundary-agent
범위: `course/*`, `common/RequestIdFilter.java`, backend `app/routers/internal.py`(계약 상대).
- 코스는 agent-api 가 주인. core-api 는 ID 만 저장하고 FK 를 걸지 않는다. 화면용 미니 정보는 `GET /internal/courses?ids=`(최대 200개 배치).
- 호출 순서: fresh 캐시 → 서킷 → HTTP(연결 300ms · 읽기 800ms) → 실패 시 stale 캐시(24h) → 없으면 `unavailable: true` 자리표시. `minis()` 는 절대 예외를 던지지 않는다.
- 쓰기 경로(`requireExisting`)는 확인이 필요하니 없는 코스는 404, 확인 불가는 503 으로 구분.
- 서킷 설정을 바꾸면 `CourseCatalogResilienceTest` 로 '보호 없음 vs 보호' 측정을 다시 하고 결과 JSON · 그림을 갱신한다.
- 헤더: `X-Internal-Token`(상수시간 비교), `X-Request-Id`(MDC 에서 꺼내 전달). 내부 경로는 Nginx 에서 외부 차단.
- 지표: `duckchive.course.lookup{result}`, `duckchive.course.remote.calls`, `resilience4j.circuitbreaker.*`, `cache.*{cache=course_mini}`.
