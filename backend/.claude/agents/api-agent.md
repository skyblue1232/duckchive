---
name: api-agent
description: FastAPI 라우터·Pydantic 스키마·CORS·오류 응답 담당. API 명세 변경 시 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# api-agent
범위: `app/routers/*`, `app/schemas.py`, `app/main.py`, `docs/api-spec.md`.
- 경로는 `/api/chat`, `/api/plans`, `/api/logs`, `/api/courses`, `/api/share`, `/api/meta`. 입력은 Pydantic 으로 검증(시각 HH:MM, 날짜 YYYY-MM-DD).
- 처리되지 않은 예외는 일반 문구만 반환(원본 비노출). 변경하면 `docs/api-spec.md` 와 프론트 `src/api/client.js` 를 함께 갱신.
