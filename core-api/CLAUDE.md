# core-api 루트 에이전트 하네스 (Spring Boot 4.2 · Java 21)

역할: 회원 · 커뮤니티 · 쪽지 · 실시간을 맡는 서버의 일관성을 지킨다. 작업을 도메인 서브 에이전트에 나눠 맡기고, 결과를 통합 테스트로 검증한다.
AI · 코스 · 일정은 agent-api(FastAPI) 가 맡는다. 코드를 서로 import 하지 않고, 계약은 HTTP JSON(`docs/api-spec.md`)뿐이다.

## 구조와 책임
```
src/main/java/com/duckchive/core/
  auth/        회원 · JWT(HS256, agent-api 와 SECRET_KEY 공유) · 레거시 PBKDF2 해시 업그레이드   → auth-agent
  community/   게시판 · 글 · 댓글 · 반응 · 랭킹 · 담기 (쓰기 JPA / 읽기 JdbcClient 집계)          → community-agent
  message/     쪽지 · 읽음 처리                                                                 → community-agent
  realtime/    WebSocket 허브 · 커밋 후 이벤트 중계                                            → realtime-agent
  course/      agent-api 코스 조회 경계 (타임아웃 · 서킷 · 캐시 · 대체 카드)                    → boundary-agent
  seed/  db/migration/   Flyway 스키마 · 시드 · 이관                                            → data-agent
  common/ config/        예외 → {detail} · 요청 ID · 보안 · CORS
src/test/      임베디드 PostgreSQL + 실제 HTTP 통합 테스트, 운영 측정(build/ops-results)        → qa-agent
Dockerfile · ../docker · ../.github/workflows                                                   → ops-agent
```

## 서브 에이전트 (`.claude/agents/`)
auth-agent · community-agent · realtime-agent · boundary-agent · data-agent · qa-agent · ops-agent

## 불변 규칙
1. 응답 계약은 FastAPI 시절과 같다: snake_case JSON, 오류는 `{detail}`, 검증 실패 422. 프론트는 바뀐 줄 몰라야 한다.
2. 반응(좋아요 · 저장 · 참여)은 카운터 컬럼이 아니라 행으로 저장하고, 수는 COUNT 로 계산한다. 토글은 `DELETE → INSERT … ON CONFLICT DO NOTHING`.
3. 목록 · 랭킹에서 N+1 금지. 한 화면 = 고정된 쿼리 수(집계 서브쿼리 · ROW_NUMBER).
4. agent-api 가 느려지거나 죽어도 커뮤니티는 응답한다. 코스 조회는 `CourseCatalog` 만 거치고, `minis()` 는 예외를 던지지 않는다.
5. 실시간 이벤트는 `@TransactionalEventListener(AFTER_COMMIT)` 에서만 보낸다. 롤백된 변경이 화면에 새면 안 된다.
6. 비밀값은 환경변수로만. 로그 · 응답에 토큰 · 키 · 원본 예외를 남기지 않는다. 500 은 고정 문구.
7. 스키마 변경은 새 Flyway 파일로만(`V{n}__*.sql`). 기존 마이그레이션은 고치지 않는다. JPA 는 `ddl-auto: validate`.
8. 운영 지표(지연 · 서킷 · 캐시 · WS)는 Micrometer 로 내보내고, 새 지표를 만들면 Grafana 대시보드(`docker/grafana/dashboards`)에도 넣는다.

## 작업 방식
- 실행: `pnpm dev:core` (임베디드 PostgreSQL 이 같이 뜸, :8080) · 테스트: `pnpm test:core`.
- 변경 전 관련 서브 에이전트 문서 확인 → 변경 → 통합 테스트. 동시성 · 장애 동작을 바꾸면 `ConcurrencyTest` · `CourseCatalogResilienceTest` 측정값을 `docs/ops/results` 로 옮기고 `pnpm docs:images` 로 그림을 다시 그린다.
- 새 엔드포인트: 컨트롤러 → 서비스 → 통합 테스트(`support/IntegrationTest` 상속, 실제 HTTP) → `docs/api-spec.md` → 프록시 경로(`CORE_PATHS`, `docker/nginx/default.conf`) 확인.
