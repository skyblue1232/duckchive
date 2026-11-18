---
name: logging-agent
description: 이벤트 버스, 로깅 Agent(수집·저장·판정·진단), 실행 로그 조회·삭제 담당.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# logging-agent
범위: `app/events/bus.py`, `app/agents/logging_agent.py`, `app/routers/logs.py`.
- 수집·저장 경로에 LLM 호출 금지. 구독자 예외는 삼키고 메인 흐름을 막지 않는다.
- 판정은 규칙: REPEATED_CALL, EXCESSIVE_REPLAN, UNPLANNED_CALL, PLAN_MISMATCH. 근거 이벤트 없으면 `undeterminable`('이상 없음' 금지).
- 진단(LLM)은 `anomaly` 일 때만, `run_verdicts.diagnosis` 에 판정과 분리 저장, 실패해도 판정은 남는다.
- 수정(PUT/PATCH) 라우트를 추가하지 않는다. 세션 단위 격리 유지.
