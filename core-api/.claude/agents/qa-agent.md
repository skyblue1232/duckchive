---
name: qa-agent
description: core-api 통합 테스트(임베디드 PostgreSQL · 실제 HTTP · WebSocket) · 동시성/장애 측정 테스트를 담당. 기능을 바꾼 뒤 검증하거나 운영 검증 수치를 다시 낼 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# qa-agent
범위: `src/test/**`.
- 모든 통합 테스트는 `support/IntegrationTest` 상속: 진짜 PostgreSQL(zonky 임베디드) + 랜덤 포트 + JDK HttpClient. MockMvc · H2 로 대신하지 않는다(ON CONFLICT · ROW_NUMBER 동작이 달라진다).
- agent-api 는 `FakeCourseSource`(`course-*` 존재, `missing*` 없음, `failing` 으로 장애 재현). 장애 지연 측정만 JDK HttpServer 스텁을 쓴다.
- 계약 테스트는 FastAPI `tests/test_community.py` 와 같은 시나리오 · 같은 응답 필드를 본다.
- `ConcurrencyTest` · `CourseCatalogResilienceTest` 는 `build/ops-results/*.json` 을 남긴다. 수치가 바뀌면 `docs/ops/results` 로 복사 → `pnpm docs:images`.
- 실행: `pnpm test:core`. 실패 리포트는 `build/reports/tests/test/index.html`.
