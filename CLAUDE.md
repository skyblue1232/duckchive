# 덕카이브 (DUCKCHIVE) — 루트 하네스

덕질을 코스·미션으로 바꿔 기록하고 자랑하고 퍼뜨리는 모바일 우선 웹앱. 기획 근거: `덕카이브_기획서.pdf`, `덕카이브_기능설계.pdf`, `AI코어프로젝트_3회차_요구사항정의서.pdf`.

## 구성 (각각 독립된 루트 에이전트 하네스를 가진다)
| 영역 | 경로 | 하네스 |
|---|---|---|
| 프론트엔드 (Vue 3 + Vite) | `frontend/` | `frontend/CLAUDE.md`, `frontend/.claude/agents/*` |
| 백엔드 (FastAPI + LangGraph) | `backend/` | `backend/CLAUDE.md`, `backend/.claude/agents/*` |
| 디자인 시스템 패키지 | `packages/design` (`@duckchive/design`) | `packages/design/CLAUDE.md` |
| 공용 설정 패키지 | `packages/config` (`@duckchive/config`) | — |

## 규칙
- 패키지 매니저는 **pnpm** 만 쓴다(`package-lock.json`/`yarn.lock` 금지). 내부 패키지는 `workspace:*` 로 참조한다.
- 프론트·백엔드는 서로의 코드를 import 하지 않는다. 계약은 `/api/*` JSON 과 `docs/api-spec.md` 뿐이다.
- 색·간격·컴포넌트·카테고리·상수는 앱 안에서 만들지 말고 `@duckchive/design`, `@duckchive/config` 에서 가져온다.
- 비밀값은 환경변수로만. 화면·로그에 키와 원본 오류를 노출하지 않는다.
- 작업은 해당 영역 루트 에이전트가 맡고, 도메인 세부는 그 영역의 서브 에이전트(`.claude/agents`)에 위임한다.

## 실행
```
pnpm install                # 워크스페이스 (frontend, packages/*) — 패키지 매니저는 pnpm 고정
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
pnpm dev:api                # http://127.0.0.1:8000  (Swagger: /docs)
pnpm dev                     # http://localhost:5173  (/api 는 8000 으로 프록시)
pnpm test:api               # 백엔드 테스트
```
