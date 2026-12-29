# 운영 문서 — core-api

운영에서 문제가 되는 상황(동시 요청, 다른 서버 장애, 느린 클라이언트, 재시작)을 **실제 PostgreSQL · 실제 HTTP 위에서 재현하고 측정**했습니다. 같은 구성을 `docker compose` 로 한 번에 띄워 볼 수 있습니다.

![운영 검증 결과](../images/ops-results.png)

## 1. 한 번에 띄우기

```bash
cp .env.example .env        # SECRET_KEY(32바이트 이상) · INTERNAL_TOKEN · POSTGRES_PASSWORD 채우기
docker compose up -d --build
```

| 주소 | 내용 |
|---|---|
| http://localhost:8088 | 웹 (Nginx → core-api / agent-api 라우팅) |
| http://localhost:3000 | Grafana — `DUCKCHIVE · core-api` 대시보드가 자동으로 뜸 |
| http://localhost:9090 | Prometheus |

브라우저가 닿는 곳은 Nginx 하나입니다. PostgreSQL · core-api · agent-api 는 compose 내부 네트워크에만 있고, 서버 간 전용 경로 `/internal/*` 는 Nginx 에서 404 로 막습니다.

## 2. 측정한 것

수치는 `core-api` 통합 테스트가 남긴 JSON(`docs/ops/results/*.json`) 그대로입니다. 다시 재려면 `pnpm test:core` → `core-api/build/ops-results` 를 `docs/ops/results` 로 복사 → `pnpm docs:images`.

### 동시성 — `ConcurrencyTest`
| 상황 | 단순 구현 | 덕카이브 |
|---|---|---|
| 같은 글에 100명이 동시에 좋아요 | 카운터 컬럼 read-modify-write → **6/100** (94건 유실) | 행 INSERT + COUNT → **100/100** |
| 한 사람이 좋아요 20번 연타 | 확인 후 INSERT → **11건 500**(PK 충돌) | `DELETE → INSERT … ON CONFLICT DO NOTHING` → **오류 0**, 최종 상태 일관 |

락이나 `synchronized` 없이 DB 제약(복합 PK)과 한 문장짜리 SQL 로 경쟁 상태를 없앴습니다. 여러 인스턴스로 늘려도 그대로 맞습니다.

### 장애 격리 — `CourseCatalogResilienceTest`
코스 정보를 주는 agent-api 를 2초씩 늦게 응답하게 만들고 커뮤니티 목록을 20번 호출했습니다.

| | 응답 시간 | agent 까지 간 호출 |
|---|---|---|
| 보호 없음 | 매번 ≈ 2,000ms | 20/20 |
| 타임아웃 800ms + 서킷브레이커 + stale 캐시 | 처음 4번 ≈ 800ms, 이후 **0ms** (대체 응답) | **4/20** |

서킷이 열린 뒤 5초가 지나면 HALF_OPEN 으로 시험 호출을 보내고, 성공하면 자동으로 CLOSED 로 돌아옵니다(같은 테스트에서 확인). 코스 서버가 완전히 죽어도 커뮤니티 글은 마지막으로 본 코스 정보(24시간 stale 캐시)나 '코스 정보를 불러오지 못했어요' 카드로 나옵니다.

### 그 밖에 테스트로 확인한 것
- **계약 호환**: FastAPI 시절 `tests/test_community.py` 시나리오를 Spring 통합 테스트로 옮겨 같은 응답 필드 · 상태 코드를 확인(프론트 수정 없이 전환).
- **실시간**: 쪽지 · 댓글 · 알림이 실제 WebSocket 클라이언트에 도착, 회원 전용일 때 비회원은 글 방 구독 불가. 전송은 커밋 후(AFTER_COMMIT)에만 일어나도록 설계.
- **보안 경계**: 비회원 쓰기 401, 남의 글 수정 · 삭제 403, 검증 실패 422, 이관 회원의 옛 비밀번호 로그인 후 bcrypt 업그레이드, agent-api `/internal` 은 토큰 없거나 틀리면 401(pytest).

## 3. 운영 기준 (대시보드 · 알림 기준)

| 지표 | Prometheus 이름 | 기준 |
|---|---|---|
| 5xx 비율 | `http_server_requests_seconds_count{status=~"5.."}` | 5분 1% 넘으면 확인, 5% 넘으면 대응 |
| p95 지연 | `http_server_requests_seconds_bucket` | 목록 p95 200ms 이하 (SLO 버킷 50/100/200/500ms/1s) |
| 코스 서버 서킷 | `resilience4j_circuitbreaker_state{name="agent_courses"}` | OPEN 이 1분 넘게 지속되면 agent-api 확인 |
| 코스 조회 결과 | `duckchive_course_lookup_total{result}` | fallback 이 늘면 사용자가 대체 카드를 보는 중 |
| 실시간 드롭 | `duckchive_realtime_dropped_total` | 느린 소켓 정리. 급증하면 네트워크 · 메시지 크기 확인 |
| DB 풀 대기 | `hikaricp_connections_pending` | 0 이 아니면 풀 크기(`DB_POOL_SIZE`) · 느린 쿼리 확인 |

## 4. 장애 대응 메모 (runbook)

| 증상 | 먼저 볼 것 | 조치 |
|---|---|---|
| 커뮤니티에 '코스 정보를 불러오지 못했어요' 카드 | 대시보드 서킷 상태 · agent-api 로그 | agent-api 복구되면 5초 안에 자동 회복. 기다리지 않으려면 core-api 재시작 |
| 특정 요청이 느리다 | 응답 헤더 `X-Request-Id` → core-api · agent-api 로그에서 같은 ID 검색 | 어느 서버 구간인지 확인 후 해당 서버 쿼리 · 외부 API 확인 |
| 배포 · 재시작 중 요청 실패 | — | Spring graceful shutdown(진행 중 요청 마무리), compose `stop_grace_period: 30s` |
| 급하게 예전 구조로 되돌리기 | — | 개발: `VITE_CORE_TARGET=off` 로 전부 FastAPI 로. FastAPI 쪽 커뮤니티 코드는 그대로 남아 있음 |

## 5. 다음 단계

- **WebSocket 수평 확장**: 지금 허브는 인스턴스 메모리에 있어 한 대일 때만 맞습니다. 여러 대로 늘리면 Redis Pub/Sub 로 인스턴스 간 이벤트를 중계하고, Nginx 에는 sticky 대신 브로커 구독으로 처리합니다.
- **부하 테스트**: k6 로 같은 시나리오를 FastAPI(SQLite)와 Spring(PostgreSQL)에 돌려 처리량 · p95 비교.
- **알림**: 위 운영 기준을 Grafana alert rule 로 옮기기.
- **배포**: 지금은 CI 통과 이미지 → Docker Hub → EC2 한 대에서 compose 로 교체. 다음은 무중단 배포(블루/그린)와 DB 를 RDS 로 분리.
