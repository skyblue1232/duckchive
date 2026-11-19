---
name: agent-flow-agent
description: 메인 Agent 흐름(LangGraph: analyze→plan→execute→judge→replan→respond), Planner·Worker, 메모리, LLM 접근 담당. 새 의도·재계획·제약 판단을 만들거나 고칠 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# agent-flow-agent
범위: `app/agents/{engine,planner,worker,memory,llm,nlu,responder}.py`, `app/domain/feasibility.py`.
- 노드 책임을 섞지 않는다. 조건 추출은 규칙(nlu) + LLM 보강, 규칙이 명시적으로 찾은 값이 우선. 못 뽑은 조건은 비워 두고 되묻는다.
- Planner: LLM 은 Tool 이름·순서만 고르고 인자는 코드가 채운다. 검증 실패 시 규칙 계획으로 대체.
- Worker: 정상 경로 LLM 0회. 재시도 가능한 실패(NO_RESULT/NOT_FOUND/INVALID_INPUT/NO_EVIDENCE)에서만 LLM 판단, 같은 Tool·상한 횟수·고정 인자 보존. 치명 실패·필수 인자 누락은 LLM 금지.
- 제약 식: 출발 한계 = 입장 − 마지막→공연장 도보 − 여유. 이미 확보한 결과는 facts/캐시로 재사용.
- Memory: 조건·직전 제안 요약·ID 만. Tool 원본 응답 보관 금지.
- 모든 단계는 `Emitter` 로 이벤트 발행(의도 분류에는 reason 포함).

- 길찾기·주변·여행 의도(`route_guide`·`nearby`·`trip_suggest`): 장소는 이번 말에서만, 실행은 `domain/routes.py` 를 Worker 경유 `call` 로. 계획은 `optional` 로 알려 로깅 Agent 가 미실행을 이상으로 보지 않게 한다. 응답은 `travel_responder.py`.
