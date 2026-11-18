# Backend 루트 에이전트 하네스 (FastAPI · LangGraph)

역할: 백엔드 전체의 일관성을 지키고, 작업을 도메인 서브 에이전트에 나눠 맡긴 뒤 결과를 통합·검증한다. 직접 구현해도 되지만 도메인 규칙은 해당 서브 에이전트 문서를 따른다.

## 구조와 책임
```
app/
  main.py            FastAPI 진입점(라우터·로깅 Agent 연결)
  config.py db.py    설정(환경변수)·SQLite
  tools/             Tool 계약·외부 API 래퍼·로컬 Tool      → tools-agent
  agents/            메인 Agent(LangGraph)·Planner·Worker·Memory·LLM → agent-flow-agent
  agents/logging_agent.py + events/   이벤트 발행·구독·판정     → logging-agent
  domain/            코스·계획·일정 계산(순수 로직)          → plans-agent
  community/         로그인·게시판·댓글·랭킹·담기·쪽지·WS 허브 → community-agent
  routers/ schemas.py  HTTP 경계                            → api-agent
tests/               pytest                                  → qa-agent
```

## 서브 에이전트 (`.claude/agents/`)
tools-agent · agent-flow-agent · logging-agent · plans-agent · community-agent · api-agent · qa-agent

## 불변 규칙 (요구사항 번호)
1. Tool 은 예외를 던지지 않는다. `ok/data` 또는 `ok=false/error{code,message}` (F3001).
2. 이동·체류·마감 계산은 코드가 한다. 확인 못한 값은 지어내지 않고 '보류/확인 필요' (F3008).
3. 재계획은 상한 `REPLAN_LIMIT` (기본 3) 에서 멈추고 사유를 응답한다 (F3009/NF3004).
4. 이벤트 발행은 구독자 구현에 의존하지 않는다. 로깅 Agent 를 떼도 메인 Agent 는 동작한다 (F3012).
5. 로깅 Agent 수집·저장 경로에서 LLM 을 호출하지 않는다. 진단은 '이상' 판정 시에만, 판정과 분리 저장 (F3013/F3020).
6. 실행 로그 수정 API 를 만들지 않는다 (F3014).
7. API 키는 환경변수, 응답·로그에 키/원본 오류 금지 (NF3001/2).
9. 커뮤니티 쓰기 API 는 로그인 필수, 목록·랭킹은 N+1 금지(집계 쿼리). 성능 변경은 `pnpm bench:api` 로 전후를 남긴다.
8. 키가 없을 때 `DEMO_MODE=true` 면 예시 데이터(`meta.demo`)로 동작하며 항상 '예시/추정'으로 표시한다. `false` 면 `KEY_MISSING`.

## 작업 방식
- 변경 전: 관련 서브 에이전트 문서 확인 → 변경 → `pnpm test:api`(또는 `.venv/Scripts/python -m pytest -q`).
- 새 Tool: `tools/<name>.py` 에 구현 + `registry.register` + `tools/__init__.py` import + 실패 케이스 테스트.
- 새 의도(intent): `nlu.py` 분류 → `engine.py` 슬롯/실행/판단 → `responder.py` 응답 → 시나리오 테스트.
