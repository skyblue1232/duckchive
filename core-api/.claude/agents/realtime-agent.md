---
name: realtime-agent
description: WebSocket 허브(/api/ws) · 방 구독 · 타이핑 · 접속 상태 · 커밋 후 이벤트 중계를 담당. 실시간 알림 · 쪽지 · 카운트 갱신을 바꿀 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# realtime-agent
범위: `realtime/*`, `config/WebSocketConfig.java`.
- 이벤트 → 전송은 `RealtimeRelay` 의 `@TransactionalEventListener(AFTER_COMMIT)` 에서만. 서비스 코드에서 허브를 직접 부르지 않는다.
- 세션은 `ConcurrentWebSocketSessionDecorator`(5초 · 256KB)로 감싼다. 느린 소켓이 다른 사람 전송을 막지 않게 넘치면 끊고 `duckchive.realtime.dropped` 를 올린다.
- 메시지 형식(`type` · 필드)은 FastAPI 시절과 같다. 프론트 `src/lib/realtime.js` 가 그대로 받는다.
- 지금은 단일 인스턴스 메모리 허브. 여러 대로 늘리면 Redis Pub/Sub 로 허브 간 중계를 붙인다(`docs/ops/README.md` 다음 단계).
- 접속 수 · 전송 · 드롭은 Micrometer 게이지/카운터로 내보낸다.
